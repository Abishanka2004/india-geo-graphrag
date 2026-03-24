import os
import streamlit as st
import json
from dotenv import load_dotenv
from SPARQLWrapper import SPARQLWrapper, JSON
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# --- CONFIGURATION ---
load_dotenv(override=True)
FUSEKI_URL = os.getenv("FUSEKI_URL", "http://localhost:3030/india_geo/query")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# --- CLASS DEFINITIONS (Same as your working script) ---
class FusekiConnector:
    def __init__(self, url):
        self.sparql = SPARQLWrapper(url)
        self.sparql.setReturnFormat(JSON)

    def run_sparql(self, query):
        clean_query = query.replace("```sparql", "").replace("```", "").strip()
        
        # SAFETY INJECTION
        prefixes = """
        PREFIX geo: <http://example.org/geo#>
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        """
        if "PREFIX" not in clean_query.upper():
            clean_query = prefixes + "\n" + clean_query
            
        try:
            self.sparql.setQuery(clean_query)
            results = self.sparql.query().convert()
            simple_results = []
            for item in results["results"]["bindings"]:
                row = {key: val['value'] for key, val in item.items()}
                simple_results.append(row)
            return simple_results
        except Exception as e:
            return {"error": str(e)}


# --- UPDATED PROMPT (Replace the old sparql_gen_prompt with this) ---
sparql_gen_prompt = """
You are a SPARQL Expert for an Indian Geography Graph.
Your ONLY job is to write a SPARQL query. Do NOT explain.

SCHEMA RULES:
1. Prefixes:
   PREFIX geo: <http://example.org/geo#>
   PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

2. MAPPING:
   - Cities -> ?c rdf:type geo:City
   - Districts -> ?d rdf:type geo:District
   - States -> ?s rdf:type geo:State
   - Link to State -> ?entity geo:inState ?stateNode

3. CRITICAL: HANDLING NAMES
   - Do NOT use exact match like: ?s geo:name "Karnataka"
   - USE FILTER REGEX for flexibility: FILTER regex(?stateName, "Karnataka", "i")
   - This handles case sensitivity ("karnataka") and extra spaces.

4. EXAMPLES (Copy these patterns):

   Ex 1: "List 5 cities in Karnataka"
   SELECT ?name WHERE {{
     ?c rdf:type geo:City ;
        geo:name ?name ;
        geo:inState ?s .
     ?s geo:name ?stateName .
     FILTER regex(?stateName, "Karnataka", "i")
   }} LIMIT 5

   Ex 2: "List 10 districts in Assam"
   SELECT ?name WHERE {{
     ?d rdf:type geo:District ;
        geo:name ?name ;
        geo:inState ?s .
     ?s geo:name ?stateName .
     FILTER regex(?stateName, "Assam", "i")
   }} LIMIT 10
"""
final_answer_prompt = """
You are a helpful geography assistant. 
I will give you a USER QUESTION and a JSON RESULT from the database.
Your job is to answer the user's question using the JSON data.
If the JSON is empty, say "I couldn't find that information in the database."

USER QUESTION: {question}
JSON RESULT: {json_data}
"""

# --- STREAMLIT UI SETUP ---
st.set_page_config(page_title="GraphRAG GeoBot", layout="wide")
st.title("🇮🇳 India Geography GraphRAG")
st.markdown("### Powered by Apache Fuseki & Llama 3.3")

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []

# Initialize Logic
if "connector" not in st.session_state:
    st.session_state.connector = FusekiConnector(FUSEKI_URL)
    st.session_state.llm = ChatGroq(temperature=0, model_name="llama-3.3-70b-versatile", groq_api_key=GROQ_API_KEY)

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- MAIN CHAT LOGIC ---
if prompt := st.chat_input("Ask about Indian Cities, Districts, or States..."):
    # 1. User Message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Assistant Logic
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("Thinking (Generating SPARQL)...")
        
        try:
            # STEP A: Generate SPARQL
            gen_chain = ChatPromptTemplate.from_messages([("system", sparql_gen_prompt), ("human", "{question}")]) | st.session_state.llm | StrOutputParser()
            sparql_query = gen_chain.invoke({"question": prompt})
            
            # Show the "Thinking" process (Optimization Proof!)
            with st.expander("See Generated SPARQL (Optimization Layer)"):
                st.code(sparql_query, language="sparql")

            # STEP B: Execute SPARQL
            results = st.session_state.connector.run_sparql(sparql_query)
            
            # STEP C: Final Answer
            final_chain = ChatPromptTemplate.from_template(final_answer_prompt) | st.session_state.llm | StrOutputParser()
            response = final_chain.invoke({"question": prompt, "json_data": json.dumps(results)})
            
            message_placeholder.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
            
        except Exception as e:
            error_msg = f"An error occurred: {str(e)}"
            message_placeholder.error(error_msg)