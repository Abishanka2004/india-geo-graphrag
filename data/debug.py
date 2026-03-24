from SPARQLWrapper import SPARQLWrapper, JSON

# 1. SETUP
sparql = SPARQLWrapper("http://localhost:3030/india_geo/query")
sparql.setReturnFormat(JSON)

# 2. THE EXACT QUERY THAT FAILED IN YOUR APP
# I copied this strictly from your screenshot.
query = """
PREFIX geo: <http://example.org/geo#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

SELECT ?name ?stateName
WHERE {
  ?d rdf:type geo:District ;
     geo:name ?name ;
     geo:inState ?s .
  ?s geo:name ?stateName .
  
  # DEBUG: Let's look for ANY state that sounds like Karnataka
  FILTER(REGEX(?stateName, "Karnataka", "i"))
}
LIMIT 5
"""

print("--- SENDING QUERY TO DATABASE ---")
sparql.setQuery(query)

try:
    ret = sparql.query().convert()
    bindings = ret["results"]["bindings"]
    
    if len(bindings) == 0:
        print("❌ RESULT: 0 ROWS. The database returned nothing.")
        print("Diagnosis: The 'Link' is broken. Districts exist, but they are not connected to a State named 'Karnataka'.")
    else:
        print(f"✅ RESULT: Found {len(bindings)} rows!")
        for item in bindings:
            d_name = item['name']['value']
            s_name = item['stateName']['value']
            print(f"   -> Found District: '{d_name}' in State: '{s_name}'")

except Exception as e:
    print(f"❌ ERROR: {e}")