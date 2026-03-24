# 🇮🇳 SET – Semantic Entity Traversal (India Geography GraphRAG)

An intelligent Q&A chatbot over Indian geographic data, built using **Knowledge Graphs + LLM (Graph RAG)**.

## 🏗️ Architecture

```
GeoNames India Data
      ↓
  ETL Scripts (loaders/)
  /              \
Apache Fuseki    Neo4j
(RDF/SPARQL)    (Property Graph/Cypher)
  |              |
Streamlit App   CLI Chatbot (rag_bot.py)
         \      /
       Llama 3.3-70B (Groq)
```

## ✨ Features
- Natural language → SPARQL/Cypher query generation via LLM
- Dual knowledge graph backends: **Apache Fuseki** (RDF) and **Neo4j**
- Tourism enrichment: LLM classifies tourist places and writes them back into Neo4j
- Streamlit web UI for interactive querying
- Query optimization benchmarking (`benchmark.py`)

## 🛠️ Setup

### 1. Install dependencies
```bash
pip install streamlit langchain-groq langchain-neo4j SPARQLWrapper python-dotenv pandas
```

### 2. Configure environment
Copy `.env.example` to `.env` and fill in your keys:
```bash
cp .env.example .env
```

### 3. Download GeoNames Data
Download `IN.zip` from [geonames.org/export](https://download.geonames.org/export/dump/) and extract `IN.txt` into the `data/` folder.

### 4. Load data into Fuseki (RDF backend)
```bash
# Generate TTL files
python data/loaders/load_states.py
python data/loaders/load_districts.py
python data/loaders/load_cities_IN.py

# Upload to Fuseki via web UI at http://localhost:3030
# Upload files from data/output/: states_IN.ttl, districts_IN.ttl, cities_IN.ttl
```

### 5. Load data into Neo4j (Property Graph backend)
```bash
python load.py
```

### 6. Run the app
```bash
streamlit run data/app.py        # Web UI (Fuseki backend)
python rag_bot.py                 # CLI bot (Neo4j backend)
```

## 📁 Project Structure
```
SET/
├── data/
│   ├── app.py                  # Streamlit web app (SPARQL + Fuseki)
│   ├── loaders/                # Scripts to generate RDF TTL files
│   │   ├── load_states.py
│   │   ├── load_districts.py
│   │   └── load_cities_IN.py
│   ├── admin1CodesASCII.txt    # State codes (GeoNames)
│   ├── admin2Codes.txt         # District codes (GeoNames)
│   └── countryInfo.txt         # Country metadata
├── rag_bot.py                  # CLI chatbot (Cypher + Neo4j + Tourism RAG)
├── load.py                     # Load GeoNames data into Neo4j
├── benchmark.py                # Query optimization benchmark
├── .env.example                # Environment variable template
└── .gitignore
```

## 🔑 Environment Variables
| Variable | Description |
|---|---|
| `GROQ_API_KEY` | Groq API key for Llama 3.3 |
| `NEO4J_URI` | Neo4j connection URI |
| `NEO4J_USERNAME` | Neo4j username |
| `NEO4J_PASSWORD` | Neo4j password |
| `FUSEKI_URL` | Apache Fuseki SPARQL endpoint |

## 📊 Data Source
- [GeoNames.org](https://www.geonames.org) — Creative Commons Attribution 4.0 License
