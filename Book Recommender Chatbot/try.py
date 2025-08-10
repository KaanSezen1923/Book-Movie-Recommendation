from neo4j import GraphDatabase
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
import os
import json

# .env yükle
load_dotenv()

# Neo4j bağlantısı
neo4j_url = os.getenv("BOOK_URI")
user = os.getenv("NEO4J_USER")
password = os.getenv("BOOK_PASSWORD")

neo4j_driver = GraphDatabase.driver(
    neo4j_url, auth=(user, password)
)

# OpenAI LLM bağlantısı
api_key = os.getenv("OPENAI_API_KEY")
llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=api_key)

# Sistem prompt
system_prompt = """
Kullanıcıdan gelen kitap sorgusunu analiz et ve JSON formatında döndür:
{{
    "Type": "Author" veya "Category",
    "Name": "İlgili yazar veya kategori adı"
}}
Sadece geçerli JSON verisi döndür, açıklama ekleme.
"""

bot_prompt="""
Sen GraphRag tabanlı kitap tavsiye chatbotusun .kullanıcıdan gelen {query} göre graph rag veri tabanında arama yapıp sana verilen {context} doğrultusunda
kullanıcılara kitap önerisivi sunacaksın.
Output şu formatta olmalı.
[{{
    "Title": "Kitap Başlığı",
    Category: "Kitap Kategorisi",
    "Author": "Yazar Adı",
    Description: "Kitap Açıklaması",
    Thumbnail: "Kitap Kapak Resmi URL'si",
    
        "Title": "Kitap Başlığı",
    Category: "Kitap Kategorisi",
    "Author": "Yazar Adı",
    Description: "Kitap Açıklaması",
    Thumbnail: "Kitap Kapak Resmi URL'si",
    
        "Title": "Kitap Başlığı",
    Category: "Kitap Kategorisi",
    "Author": "Yazar Adı",
    Description: "Kitap Açıklaması",
    Thumbnail: "Kitap Kapak Resmi URL'si",
    
        "Title": "Kitap Başlığı",
    Category: "Kitap Kategorisi",
    "Author": "Yazar Adı",
    Description: "Kitap Açıklaması",
    Thumbnail: "Kitap Kapak Resmi URL'si",
    
        "Title": "Kitap Başlığı",
    Category: "Kitap Kategorisi",
    "Author": "Yazar Adı",
    Description: "Kitap Açıklaması",
    Thumbnail: "Kitap Kapak Resmi URL'si",
    
    
}}]
"""


def decide_query_type(user_input):
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("user", "{user_input}"),
        ]
    )

    chain = prompt | llm
    try:
        response = chain.invoke({"user_input": user_input})
        content = response.content.strip()

        # JSON parse
        data = json.loads(content)
        print(f"Parsed JSON: {data}")
        return data.get("Type"), data.get("Name")

    except Exception as e:
        print(f"Error during query type decision: {e}")
        return None, None
    
def  recommend_books(query, context):
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", bot_prompt),
            ("user", query,),
        ]
    )

    chain = prompt | llm
    try:
        response = chain.invoke({"query": query, "context": context})
        content = response.content.strip()
        print(f"Response: {content}")
        return json.loads(content)
    except Exception as e:
        print(f"Error during book recommendation: {e}")
        return []

# Cypher sorguları
query_map = {
    "Author": """
        MATCH (b:Book)-[:WRITTEN_BY]->(a:Author)
        WHERE toLower(a.name) CONTAINS toLower($name)
        RETURN b.title AS title, b.book_id AS id, b.thumbnail AS thumbnail, 
               b.description AS description, b.published_year AS year, b.categories AS categories,
               b.num_pages AS pages 
        LIMIT 10
    """,
    "Category": """
        MATCH (b:Book)-[:HAS_CATEGORY]->(c:Category)
        WHERE toLower(c.name) CONTAINS toLower($name) 
        RETURN b.title AS title, b.book_id AS id, b.thumbnail AS thumbnail, 
               b.description AS description, b.published_year AS year, b.categories AS categories,
               b.num_pages AS pages 
        LIMIT 10
    """
}


# Kullanıcıdan sorgu al
query = input("Lütfen kitap sorgunuzu girin: ")
query_type, name = decide_query_type(query)
print(f"\nSorgu türü: {query_type}, Aranan: {name}")

print(f"Belirlenen sorgu türü: {query_type}, Aranan: {name}")

if query_type not in query_map or not name:
    print("Sorgu türü belirlenemedi. Lütfen yazar veya kategori belirtin.")
else:
    with neo4j_driver.session() as session:
        try:
            result = session.run(query_map[query_type], {"name": name})

            books = [record for record in result]

            """if books:
                for book in books:
                    print(f"\n📖 Title: {book['title']} ({book['year']})")
                    print(f"ID: {book['id']}, Pages: {book['pages']}")
                    print(f"Description: {book['description']}")
                    print(f"Thumbnail: {book['thumbnail']}")"""
                    
            if books:
                context = json.dumps(books)
                recommendations = recommend_books(query, context)
                print("\n📚 Kitap Önerileri:")
                for rec in recommendations:
                    print(f"\n📖 Title: {rec['Title']}")
                    print(f"Category: {rec['Category']}")
                    print(f"Author: {rec['Author']}")
                    print(f"Description: {rec['Description']}")
                    print(f"Thumbnail: {rec['Thumbnail']}")
            else:
                print("❌ Hiç kitap bulunamadı.")
        except Exception as e:
            print(f"Error executing query: {e}")

