import os
import json
from dotenv import load_dotenv
from SPARQLWrapper import SPARQLWrapper, JSON
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# --- CONFIGURATION ---
load_dotenv()
FUSEKI_URL = os.getenv("FUSEKI_URL", "http://localhost:3030/india_geo/query")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# --- 1. THE ROBUST CONNECTOR ---
class FusekiConnector:
    def __init__(self, url):
        self.sparql = SPARQLWrapper(url)
        self.sparql.setReturnFormat(JSON)

    def run_sparql(self, query):
        # 1. Clean up markdown
        clean_query = query.replace("```sparql", "").replace("```", "").strip()
        
        # 2. SAFETY INJECTION: Force Prefixes if missing
        # This fixes the "Unresolved prefixed name" error instantly.
        prefixes = """
        PREFIX geo: <http://example.org/geo#>
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        """
        if "PREFIX" not in clean_query.upper():
            clean_query = prefixes + "\n" + clean_query
            
        print(f"\n[DEBUG] Executing SPARQL:\n{clean_query}") 
        
        try:
            self.sparql.setQuery(clean_query)
            results = self.sparql.query().convert()
            
            simple_results = []
            for item in results["results"]["bindings"]:
                row = {key: val['value'] for key, val in item.items()}
                simple_results.append(row)
            return simple_results
        except Exception as e:
            return f"Error: {str(e)}"

# --- 2. THE OPTIMIZATION PROMPT ---
system_prompt = """
You are a SPARQL Expert for an Indian Geography Graph.
Your ONLY job is to write a SPARQL query. Do NOT explain.

RULES:
1. Use ONLY these prefixes:
   PREFIX geo: <http://example.org/geo#>
   PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

2. LOGIC:
   - City -> geo:City
   - State -> geo:State
   - Link -> geo:inState
   - Name -> geo:name

3. EXAMPLE:
   Query: "Cities in Karnataka"
   SELECT ?name WHERE {{
     ?c rdf:type geo:City ;
        geo:name ?name ;
        geo:inState ?s .
     ?s geo:name "Karnataka" .
   }}
"""

# --- MAIN PIPELINE ---

# 1. Setup
llm = ChatGroq(temperature=0, model_name="llama-3.3-70b-versatile", groq_api_key=GROQ_API_KEY)
connector = FusekiConnector(FUSEKI_URL)

# 2. Generation Chain
prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{question}"),
])
generate_chain = prompt | llm | StrOutputParser()

# 3. RUN TEST
question = "List 5 cities in the state of Karnataka."

print(f"--- Question: {question} ---")

# Step A: Generate
generated_sparql = generate_chain.invoke({"question": question})

# Step B: Execute
data = connector.run_sparql(generated_sparql)

print(f"\n--- Database Results ---")
print(json.dumps(data, indent=2))