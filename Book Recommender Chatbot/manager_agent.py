from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from movie_category_agent import CategoryAgent
from movie_recommender_agent import RecommenderAgent
from book_category_agent import BookCategoryAgent
from book_recommender_agent import BookRecommenderAgent
from dotenv import load_dotenv
import os
import json

load_dotenv()

class ManagerAgent:
    def __init__(self, api_key, movie_config, book_config):
        self.llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=api_key)
        self.system_prompt = """
Analyze the user request: '{{query}}'
Determine whether the user is asking for a **Movie** or a **Book** recommendation.

Output JSON only:
{{
    "Type": "Movie" or "Book"
}}
Only return valid JSON without any explanation.
"""

        # Agent instances
        self.movie_category_agent = CategoryAgent(api_key, movie_config["uri"], movie_config["user"], movie_config["password"])
        self.movie_recommender_agent = RecommenderAgent(api_key)

        self.book_category_agent = BookCategoryAgent(api_key, book_config["uri"], book_config["user"], book_config["password"])
        self.book_recommender_agent = BookRecommenderAgent(api_key)

    def decide_type(self, query):
        """LLM ile Movie / Book ayrımı yapar"""
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.system_prompt),
                ("user", "{query}"),
            ]
        )
        chain = prompt | self.llm
        try:
            response = chain.invoke({"query": query})
            data = json.loads(response.content)
            return data.get("Type", None)
        except Exception as e:
            print("❌ Type decision error:", e)
            return None

    def recommend(self, query):
        """Kullanıcı isteğine göre ilgili agentları çağırır"""
        content_type = self.decide_type(query)
        if not content_type:
            return {"error": "Could not determine content type."}

        if content_type.lower() == "movie":
            # Movie recommendation flow
            category_results = self.movie_category_agent.category_agent(query)
            recommendations = self.movie_recommender_agent.recommend(query, category_results)
            return {"Type": "Movie","Context":category_results, "Recommendations": recommendations}

        elif content_type.lower() == "book":
            # Book recommendation flow
            category_results = self.book_category_agent.category_agent(query)
            recommendations = self.book_recommender_agent.recommend(query, category_results)
            return {"Type": "Book","Context":category_results, "Recommendations": recommendations}

        else:
            return {"error": f"Unknown type: {content_type}"}


if __name__ == "__main__":
    # ENV değişkenleri
    api_key = os.getenv("OPENAI_API_KEY")

    movie_config = {
        "uri": os.getenv("MOVIE_URI"),
        "user": os.getenv("NEO4J_USER"),
        "password": os.getenv("MOVIE_PASSWORD"),
    }
    book_config = {
        "uri": os.getenv("BOOK_URI"),
        "user": os.getenv("NEO4J_USER"),
        "password": os.getenv("BOOK_PASSWORD"),
    }

    manager = ManagerAgent(api_key, movie_config, book_config)

    # Kullanıcıdan sorgu
    user_query = input("Lütfen sorgunuzu girin : ")
    if  user_query.strip():
        result = manager.recommend(user_query)
        print(json.dumps(result, indent=2, ensure_ascii=False))
