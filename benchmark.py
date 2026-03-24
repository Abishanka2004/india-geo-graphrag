import os
import time
from dotenv import load_dotenv
from neo4j import GraphDatabase

# --- CONFIGURATION ---
load_dotenv()
URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
AUTH = (os.getenv("NEO4J_USERNAME", "neo4j"), os.getenv("NEO4J_PASSWORD", ""))

def run_query(session, query, description):
    print(f"\n--- {description} ---")
    start_time = time.time()
    
    # Run the query
    result = session.run(query)
    records = list(result) # Consume results to ensure it actually finishes
    
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"Result Count: {len(records)}")
    if len(records) > 0:
        print(f"Sample Data: {records[0].data()}") # Show first result
    print(f"⏱️ TIME TAKEN: {duration:.4f} seconds")
    return duration

def main():
    with GraphDatabase.driver(URI, auth=AUTH) as driver:
        with driver.session() as session:
            
            # --- TASK A: The "Complex" Question ---
            # Question: "Which States in India have the most Districts?"
            
            # 1. THE "BAD" WAY (Unoptimized)
            # This query touches every node and filters manually (simulating a dumb LLM)
            bad_query = """
            MATCH (n)
            WHERE n.country = 'IN' 
            MATCH (n)<-[:LOCATED_IN]-(d)
            RETURN n.name, count(d) as district_count
            ORDER BY district_count DESC LIMIT 5
            """
            t1 = run_query(session, bad_query, "Bad/Slow Query")

            # 2. THE "GOOD" WAY (Optimized)
            # This uses labels (State) and direct paths, which is much faster.
            good_query = """
            MATCH (s:State {country: 'IN'})<-[:LOCATED_IN]-(d:District)
            RETURN s.name, count(d) as district_count
            ORDER BY district_count DESC LIMIT 5
            """
            t2 = run_query(session, good_query, "Good/Optimized Query")

            # --- CONCLUSION ---
            print("\n==============================")
            print(f"Optimization Improvement: {((t1 - t2) / t1) * 100:.2f}% faster")
            print("==============================")

if __name__ == "__main__":
    main()