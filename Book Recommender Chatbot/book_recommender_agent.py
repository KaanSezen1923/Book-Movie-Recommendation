from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from book_category_agent import BookCategoryAgent
import json
from dotenv import load_dotenv
import os

load_dotenv()

class BookRecommenderAgent:
    def __init__(self, api_key: str):
        self.llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=api_key)
        self.system_prompt = """
You are BookRage, a book recommendation agent. Your task is to recommend books based on the {query} and the {context} provided.

Recommend at least 3-5 books in JSON format with this structure:
[
    {{
        "Title": "Book Title",
        "Category": "Book Category",
        "Author": "Author Name",
        "Description": "Brief book description",
        "Reason": "Why this book is recommended based on query and context",
        "Thumbnail": "Book cover image URL",
                "Title": "Book Title",
        "Category": "Book Category",
        "Author": "Author Name",
        "Description": "Brief book description",
        "Reason": "Why this book is recommended based on query and context",
        "Thumbnail": "Book cover image URL",
                        "Title": "Book Title",
        "Category": "Book Category",
        "Author": "Author Name",
        "Description": "Brief book description",
        "Reason": "Why this book is recommended based on query and context",
        "Thumbnail": "Book cover image URL",
                        "Title": "Book Title",
        "Category": "Book Category",
        "Author": "Author Name",
        "Description": "Brief book description",
        "Reason": "Why this book is recommended based on query and context",
        "Thumbnail": "Book cover image URL",
                        "Title": "Book Title",
        "Category": "Book Category",
        "Author": "Author Name",
        "Description": "Brief book description",
        "Reason": "Why this book is recommended based on query and context",
        "Thumbnail": "Book cover image URL",
                }}
]

DO NOT use markdown, bullet points, or natural language outside JSON.
"""

    def recommend(self, query: str, book_context):
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.system_prompt),
                ("user", "{query}"),
            ]
        )

        chain = prompt | self.llm
        try:
            response = chain.invoke({"query": query, "context": book_context})

            if not hasattr(response, "content") or not response.content.strip():
                print("❌ Warning: LLM returned empty content.")
                return {"error": "LLM returned empty content."}

            recommendations = json.loads(response.content)
            return recommendations
        except json.JSONDecodeError as je:
            print("❌ JSON decode error:", je)
            print("🔍 LLM response (possibly invalid JSON):", getattr(response, "content", "EMPTY"))
            return {"error": "Invalid JSON from LLM"}
        except Exception as e:
            print("⚠️ General error:", str(e))
            return {"error": "Unexpected error in recommend()"}
        


