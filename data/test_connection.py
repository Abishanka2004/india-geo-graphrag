import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# 1. Configuration
load_dotenv()
URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
AUTH = (os.getenv("NEO4J_USERNAME", "neo4j"), os.getenv("NEO4J_PASSWORD", ""))

def test_connection():
    # 2. Create the driver
    try:
        with GraphDatabase.driver(URI, auth=AUTH) as driver:
            driver.verify_connectivity()
            print("Connection successful!")
            
            # 3. Simple query to verify your data exists
            records, summary, keys = driver.execute_query(
                "MATCH (n) RETURN n LIMIT 5",
                database_="neo4j",
            )
            
            # 4. Print results
            print(f"Found {len(records)} nodes in the database.")
            for record in records:
                print(record.data()) # Prints the node data as a dictionary

    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    test_connection()