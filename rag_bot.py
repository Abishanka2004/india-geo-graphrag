import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
from langchain_core.prompts import PromptTemplate

# ---------------- CONFIGURATION ----------------
load_dotenv()
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY", "")

NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")

# ---------------- SYNTHESIS LAYER ----------------
def synthesize_response(user_question, db_results, llm):
    """
    Converts raw Neo4j results into a clear, human-readable answer.
    Works for:
    - Entity lists
    - Aggregations (COUNT, SUM, etc.)
    - Empty results
    """

    system_instruction = """
    You are a helpful Data Analyst Assistant.

    You MUST answer ONLY using the database results provided.

    Rules:
    1. If the result is a single number, explain it clearly (e.g., "There are 50 districts").
    2. If the result is a list of records, summarize them in a natural sentence.
    3. If names are present with a State/Region, ALWAYS include them.
    4. Do NOT expose raw JSON or Python structures.
    5. If the result is empty or null, politely say no data was found.
    6. If the database result is empty, DO NOT guess.
    7. Clearly say no matching data was found in the knowledge graph.
    """

    user_message = f"""
    User Question: {user_question}
    Database Results: {db_results}

    Final Answer:
    """

    response = llm.invoke([
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": user_message}
    ])

    return response.content


def tourism_rag_enrichment(places, llm):
    """
    Uses RAG to semantically identify tourist places
    from raw geographic data.
    """

    if not places:
        return "No places were found in the database."

    prompt = f"""
You are a geography and tourism expert.

You are given a list of places from West Bengal extracted from a geographic database.
Each place has a name and a feature code.
IMPORTANT:
- Return ONLY rows in the format: Place | Category | Reason
- DO NOT include headings, explanations, or empty lines
- If no tourist places exist, return NOTHING

Your tasks:
1. Identify which places are tourist destinations.
2. Classify each tourist place into ONE category:
   - Hill Station
   - Heritage / Cultural
   - Wildlife / Nature
   - Religious
   - Beach
3. Ignore places that are purely administrative or residential.

Return the answer strictly in this format:

Tourist Place | Category | Reason

Places:
{places}
"""

    response = llm.invoke(prompt)
    return response.content

def parse_rag_output(rag_text: str):
    """
    Parses RAG output of the form:
    Place | Category | Reason
    """
    parsed = []

    for line in rag_text.splitlines():
        if "|" not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3:
            continue

        place, category, reason = parts
        parsed.append({
            "place": place,
            "category": category,
            "reason": reason
        })

    return parsed
def persist_tourism_enrichment(graph, enriched_places):
    query = """
    MATCH (p:Place)
    WHERE toLower(p.name) CONTAINS toLower($place)
    MERGE (c:TouristCategory {name:$category})
    MERGE (p)-[r:IS_TOURIST_PLACE]->(c)
    SET r.reason = $reason,
        r.source = "LLM_RAG"
    """

    for item in enriched_places:
        graph.query(
            query,
            {
                "place": item["place"],
                "category": item["category"],
                "reason": item["reason"]
            }
        )


# ---------------- MAIN CHAT LOOP ----------------
def run_chat():
    print("--- Initializing Graph RAG System ---")

    # 1. Connect to Neo4j
    try:
        graph = Neo4jGraph(
            url=NEO4J_URI,
            username=NEO4J_USERNAME,
            password=NEO4J_PASSWORD
        )
        graph.refresh_schema()
        print("✅ Connected to Neo4j Knowledge Graph")
    except Exception as e:
        print(f"❌ Neo4j Connection Failed: {e}")
        return

    # 2. Initialize LLM
    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0
    )
    print("✅ Connected to Llama 3 (Groq)")
    cypher_prompt = PromptTemplate(
    input_variables=["schema", "question"],
    template="""
You are a Neo4j Cypher expert.

You MUST generate Cypher queries using ONLY the following schema rules:

{schema}

Rules:
1. Districts are connected to States ONLY via :PARENT_OF
2. Places are connected to Districts ONLY via :PARENT_OF
3. States are NOT countries
4. DO NOT use relationships like :LOCATED_IN
5. To find districts of a state, ALWAYS use:
   MATCH (s:State {{name: '<state_name>'}})-[:PARENT_OF]->(d:District)
6. To find places in a state:
   MATCH (s:State {{name: '<state_name>'}})-[:PARENT_OF]->(d:District)-[:PARENT_OF]->(p:Place)
7. If a property or category (like tourism type) is NOT explicitly present in the schema,
8. DO NOT invent filters. Return all related Place nodes instead.
9. NEVER count District without a State context.
10. If the user asks a generic count, prefer State-scoped aggregation.
User Question:
{question}

Return ONLY valid Cypher.
"""
)

    # 3. Create GraphCypherQAChain
    chain = GraphCypherQAChain.from_llm(
    llm=llm,
    graph=graph,
    verbose=True,
    return_direct=True,
    allow_dangerous_requests=True,
    cypher_prompt=cypher_prompt
)



    # 4. Interactive Loop
    print("\n🤖 Graph AI Ready! (Type 'exit' to stop)")
    print("Examples:")
    print(" - Which district has the most places?")
    print(" - How many districts are there in total?")

    while True:
        question = input("\nYou: ")
        if question.lower() in ["exit", "quit"]:
            break

        try:
            if "tourist" in question.lower():
                check_query = """MATCH (p:Place)-[:IS_TOURIST_PLACE]->(c:TouristCategory)
    RETURN p.name AS place, c.name AS category
    """
                existing = graph.query(check_query)

                if existing:
                     answer = "\n".join(
            [f"{r['place']} ({r['category']})" for r in existing]
        )
                     print(f"AI:\nThe tourist places in West Bengal are:\n{answer}")
                     continue



                cypher = """
                MATCH (s:State {name:'West Bengal'})-[:PARENT_OF]->(d:District)-[:PARENT_OF]->(p:Place)
                RETURN p.name AS place, p.feature_code AS code, d.name AS district
                LIMIT 30
                """

                results = graph.query(cypher)

                formatted_places = "\n".join(
                    [f"{r['place']} ({r['code']}) - {r['district']}" for r in results]
                )

                final_answer = tourism_rag_enrichment(formatted_places, llm)
                print(f"AI:\n{final_answer}")

                parsed = parse_rag_output(final_answer)
                persist_tourism_enrichment(graph, parsed)
                continue   # ⬅️ IMPORTANT: skips GraphCypherQAChain
            # Step A: Raw DB result
            execution_result = chain.invoke(question)
            raw_data = execution_result["result"]
            if not raw_data:
                retry_question = (
                    question + "(Use State-[:PARENT_OF]->District and District-[:PARENT_OF]->Place only)"
                )
                execution_result = chain.invoke(retry_question)
                raw_data = execution_result["result"]

            # Step B: Synthesis
            final_answer = synthesize_response(question, raw_data, llm)

            print(f"AI: {final_answer}")

            parsed = parse_rag_output(final_answer)

            persist_tourism_enrichment(graph, parsed)

            print(" Tourism knowledge stored in Neo4j")

        except Exception as e:
            print(f"⚠️ Error: {e}")

# ---------------- ENTRY POINT ----------------
if __name__ == "__main__":
    run_chat()
