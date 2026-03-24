import pandas as pd
from neo4j import GraphDatabase
import time

# --- CONFIGURATION ---
URI = "neo4j://localhost:7687" # or your Aura DB URI
AUTH = ("neo4j", "your_password") # <--- REPLACE THIS WITH YOUR REAL PASSWORD
DATA_DIR = "./data/" # Folder where your files are

# Connect to Neo4j
driver = GraphDatabase.driver(URI, auth=AUTH)

def execute_batch(query, data, batch_size=1000):
    """Helper to execute queries in batches to avoid memory issues"""
    total = len(data)
    with driver.session() as session:
        for i in range(0, total, batch_size):
            batch = data[i:i+batch_size]
            session.run(query, batch=batch)
            print(f"Processed {min(i+batch_size, total)} / {total} records", end="\r")
    print(f"\nCompleted: {query[:50].strip()}...")

def clean_dataframe(df):
    """Replaces NaN with None/Empty string for Neo4j compatibility"""
    return df.where(pd.notnull(df), None)

# --- STEP 1: LOAD COUNTRY INFO ---
print("\n--- Processing Country Info ---")
cols_country = ['iso', 'iso3', 'iso-numeric', 'fips', 'country', 'capital', 'area', 'population']
# Note: Ensure countryInfo.txt exists in your data folder
df_country = pd.read_csv(f"{DATA_DIR}countryInfo.txt", sep="\t", comment='#', names=cols_country + ['curr', 'curr_code', 'tld', 'zip', 'phone', 'regex', 'lang', 'neighbors', 'equiv'], usecols=cols_country, dtype=str)
df_country = clean_dataframe(df_country)

q_country = """
UNWIND $batch as row
MERGE (c:Country {code: row.iso})
SET c.name = row.country, c.population = toInteger(row.population)
"""
execute_batch(q_country, df_country.to_dict('records'))


# --- STEP 2: LOAD ADMIN1 (STATES) ---
print("\n--- Processing Admin1 (States) ---")
# Format of admin1 file: "IN.28   West Bengal  ..."
df_admin1 = pd.read_csv(f"{DATA_DIR}admin1CodesASCII.txt", sep="\t", names=['code', 'name', 'nameAscii', 'geonameid'], dtype=str)
df_admin1 = clean_dataframe(df_admin1)

# We split "IN.28" into ["IN", "28"] to link to Country
df_admin1['country_code'] = df_admin1['code'].apply(lambda x: x.split('.')[0])
df_admin1['admin1_code'] = df_admin1['code'].apply(lambda x: x.split('.')[1] if '.' in x else '')

q_admin1 = """
UNWIND $batch as row
MATCH (c:Country {code: row.country_code})
MERGE (s:State {code: row.admin1_code, country: row.country_code})
SET s.name = row.name, s.geonameid = row.geonameid
MERGE (s)-[:LOCATED_IN]->(c)
"""
execute_batch(q_admin1, df_admin1.to_dict('records'))


# --- STEP 3: LOAD ADMIN2 (DISTRICTS) ---
print("\n--- Processing Admin2 (Districts) ---")
# Format: "IN.28.632  ..."
df_admin2 = pd.read_csv(f"{DATA_DIR}admin2Codes.txt", sep="\t", names=['code', 'name', 'nameAscii', 'geonameid'], dtype=str)
df_admin2 = clean_dataframe(df_admin2)

# Split "IN.28.632" -> Country: IN, Admin1: 28, Admin2: 632
df_admin2['country_code'] = df_admin2['code'].apply(lambda x: x.split('.')[0])
df_admin2['admin1_code'] = df_admin2['code'].apply(lambda x: x.split('.')[1] if len(x.split('.')) > 1 else '')
df_admin2['admin2_code'] = df_admin2['code'].apply(lambda x: x.split('.')[2] if len(x.split('.')) > 2 else '')

q_admin2 = """
UNWIND $batch as row
MATCH (s:State {code: row.admin1_code, country: row.country_code})
MERGE (d:District {code: row.admin2_code, state_code: row.admin1_code, country: row.country_code})
SET d.name = row.name, d.geonameid = row.geonameid
MERGE (d)-[:LOCATED_IN]->(s)
"""
execute_batch(q_admin2, df_admin2.to_dict('records'))


# --- STEP 4: LOAD PLACES (IN.txt) ---
print("\n--- Processing Places (IN.txt) ---")
cols_places = ['geonameid', 'name', 'asciiname', 'alternatenames', 'latitude', 'longitude', 'feature class', 'feature code', 'country code', 'cc2', 'admin1 code', 'admin2 code', 'admin3 code', 'admin4 code', 'population', 'elevation', 'dem', 'timezone', 'modification date']
# Reading only necessary columns to save memory
df_places = pd.read_csv(f"{DATA_DIR}IN.txt", sep="\t", names=cols_places, usecols=['geonameid', 'name', 'latitude', 'longitude', 'feature code', 'admin1 code', 'admin2 code'], dtype=str)
df_places = clean_dataframe(df_places)

q_places = """
UNWIND $batch as row
MERGE (p:Place {id: row.geonameid})
SET p.name = row.name, 
    p.lat = toFloat(row.latitude), 
    p.long = toFloat(row.longitude), 
    p.feature_code = row['feature code']

// Try to link to District
WITH p, row
MATCH (d:District {code: row['admin2 code'], state_code: row['admin1 code'], country: 'IN'})
MERGE (p)-[:LOCATED_IN]->(d)
"""
# Note: For simplicity, this query links only to Districts. 
# You might want a second pass to link directly to State if District is missing.
execute_batch(q_places, df_places.to_dict('records'))


# --- STEP 5: LOAD HIERARCHY ---
print("\n--- Processing Hierarchy ---")
df_hier = pd.read_csv(f"{DATA_DIR}hierarchy.txt", sep="\t", names=['parentId', 'childId', 'type'], dtype=str)
df_hier = clean_dataframe(df_hier)

q_hier = """
UNWIND $batch as row
MATCH (parent {geonameid: row.parentId})
MATCH (child {geonameid: row.childId})
MERGE (parent)-[:PARENT_OF]->(child)
"""
# Note: This might fail if the parent/child nodes weren't created in previous steps.
# Ensure only IN hierarchy links are processed or handle missing nodes gracefully.
execute_batch(q_hier, df_hier.to_dict('records'))

print("\n--- DONE! Database Populated ---")
driver.close()