import pandas as pd
from neo4j import GraphDatabase
from tqdm import tqdm
import traceback
import math

class BookDataPreprocessor:
    def __init__(self, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))

    def parse_csv(self, filepath: str) -> pd.DataFrame:
        try:
            print("Step 1: Reading CSV...")
            df = pd.read_csv(filepath)

            required_columns = ["book_id", "title", "authors", "thumbnail", "categories", "description", "published_year", "num_pages"]
            missing = [col for col in required_columns if col not in df.columns]
            if missing:
                raise ValueError(f"Missing columns: {missing}")

            df.fillna('', inplace=True)

            df['categories'] = df['categories'].apply(lambda x: [c.strip() for c in str(x).split(',')] if x else [])
            df['author'] = df['authors'].apply(lambda x: [a.strip() for a in str(x).split(';')] if x else [])

            print("Step 1 completed. Sample:")
            print(df.head(2))

            return df

        except Exception as e:
            print("Error parsing CSV:", str(e))
            traceback.print_exc()
            raise

    def load_to_neo4j(self, df: pd.DataFrame,):
        try:
            with self.driver.session() as session:
                print("Step 2: Loading to Neo4j...")

                session.run("MATCH (n) DETACH DELETE n")

                print("Creating indexes...")
                session.run("CREATE INDEX book_id IF NOT EXISTS FOR (b:Book) ON (b.book_id)")
                session.run("CREATE INDEX author_name IF NOT EXISTS FOR (a:Author) ON (a.name)")
                session.run("CREATE INDEX category_name IF NOT EXISTS FOR (c:Category) ON (c.name)")

               

       

                for _, row in df.iterrows():
                        # Create Book node
                        book_query = """
                        CREATE (b:Book {
                            book_id: $book_id, 
                            title: $title, 
                            author: $authors,
                            categories: $categories,
                            thumbnail: $thumbnail, 
                            description: $description, 
                            published_year: $published_year, 
                            num_pages: $num_pages
                        })
                        """
                        session.run(book_query, {
                            "book_id": row['book_id'],
                            "title": row['title'],
                            "authors": row['author'],
                            "categories": row['categories'],
                            "thumbnail": row['thumbnail'],
                            "description": row['description'],
                            "published_year": row['published_year'],
                            "num_pages": row['num_pages']
                        })

                        # Author relationships
                        for author in row['author']:
                            session.run("""
                            MERGE (a:Author {name: $author_name})
                            WITH a
                            MATCH (b:Book {book_id: $book_id})
                            CREATE (b)-[:WRITTEN_BY]->(a)
                            """, {
                                "author_name": author,
                                "book_id": row['book_id']
                            })

                        # Category relationships
                        for category in row['categories']:
                            session.run("""
                            MERGE (c:Category {name: $category_name})
                            WITH c
                            MATCH (b:Book {book_id: $book_id})
                            CREATE (b)-[:HAS_CATEGORY]->(c)
                            """, {
                                "category_name": category,
                                "book_id": row['book_id']
                            })

                print("All batches loaded successfully.")

        except Exception as e:
            print("Error loading to Neo4j:", str(e))
            traceback.print_exc()
            raise

    def close(self):
        self.driver.close()


def main():
    processor = BookDataPreprocessor(
        neo4j_uri="neo4j+s://e10e967f.databases.neo4j.io",
        neo4j_user="neo4j",
        neo4j_password="eiYDbbgXeUjppayciy8Dao3LzEETSdXmpnwytNd1z2g"
    )

    try:
        df = processor.parse_csv("cleaned_data.csv")
        processor.load_to_neo4j(df)
    finally:
        processor.close()

if __name__ == "__main__":
    main()

        
