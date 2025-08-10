from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from neo4j import GraphDatabase
import json
from dotenv import load_dotenv
import os

load_dotenv()

class BookCategoryAgent:
    def __init__(self, api_key: str, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        self.llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=api_key)
        self.neo4j_driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        self.system_prompt = """
Analyze the user query: '{{query}}' and categorize it into one of the following:

- "Author" (e.g., Stephen King, J.K. Rowling)
- "Category" (e.g., Science Fiction, Mystery, History, Fantasy, Romance, Horror)

Expected Output:
JSON format:
{{
    "Category": "Author" or "Category",
    "Name": "Name of the author or category"
}}  
Only return valid JSON.
"""

        self.query_map = {
            "Author": """
                MATCH (b:Book)-[:WRITTEN_BY]->(a:Author)
                WHERE toLower(a.name) CONTAINS toLower($param)
                RETURN b.title AS title, b.book_id AS id, b.thumbnail AS thumbnail, 
                       b.description AS description, b.published_year AS year, 
                       b.categories AS categories, b.num_pages AS pages 
                LIMIT 10
            """,
            "Category": """
                MATCH (b:Book)-[:HAS_CATEGORY]->(c:Category)
                WHERE toLower(c.name) CONTAINS toLower($param)
                RETURN b.title AS title, b.book_id AS id, b.thumbnail AS thumbnail, 
                       b.description AS description, b.published_year AS year, 
                       b.categories AS categories, b.num_pages AS pages 
                LIMIT 10
            """
        }
        self.category = None
        self.name = None

    def category_agent(self, query: str):
        """Kullanıcı sorgusunu LLM ile sınıflandırır ve Neo4j'den ilgili kitapları çeker."""
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.system_prompt),
                ("user", "{query}"),
            ]
        )
        chain = prompt | self.llm
        response = chain.invoke({"query": query})

        try:
            json_response = json.loads(response.content)
        except json.JSONDecodeError:
            print("❌ JSON parse error. LLM cevabı:", response.content)
            return []

        self.category = json_response.get("Category", "").strip()
        self.name = json_response.get("Name", "").strip()

        if not self.category or not self.name:
            print("⚠️ Category veya Name bulunamadı.")
            return []

        return self.neo4j_query(self.category, self.name)

    def neo4j_query(self, category: str, name: str):
        """Neo4j üzerinde ilgili sorguyu çalıştırır."""
        query = self.query_map.get(category)
        if not query:
            print(f"⚠️ Geçersiz kategori: {category}")
            return []
        with self.neo4j_driver.session() as session:
            return session.run(query, {"param": name}).data()

    def close(self):
        if self.neo4j_driver:
            self.neo4j_driver.close()


if __name__ == "__main__":
    # Ortam değişkenleri
    neo4j_url = os.getenv("BOOK_URI")
    user = os.getenv("NEO4J_USER")
    password = os.getenv("BOOK_PASSWORD")
    api_key = os.getenv("OPENAI_API_KEY")

    category_agent = BookCategoryAgent(api_key=api_key, neo4j_uri=neo4j_url, neo4j_user=user, neo4j_password=password)
    
    user_query = "Recommend books by  John Steinbeck"
    results = category_agent.category_agent(user_query)
    print(results)
    
    category_agent.close()
