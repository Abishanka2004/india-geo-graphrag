# data/loaders/load_cities.py

from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, XSD
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # data/
INPUT_FILE = os.path.join(BASE_DIR, "IN.txt")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "cities.ttl")

os.makedirs(OUTPUT_DIR, exist_ok=True)

GEO = Namespace("http://example.org/geo#")

g = Graph()
g.bind("geo", GEO)

city_count = 0

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split("\t")
        if len(parts) < 15:
            continue

        geoname_id = parts[0]
        name = parts[1]
        latitude = parts[4]
        longitude = parts[5]
        feature_code = parts[7]
        population = parts[14]
        admin1 = parts[10]  # state code
        admin2 = parts[11]  # district code

        # ✅ ONLY populated places
        if not feature_code.startswith("PPL"):
            continue

        city_uri = URIRef(f"{GEO}city_IN_{geoname_id}")
        state_uri = URIRef(f"{GEO}state_IN_{admin1}")
        district_uri = URIRef(f"{GEO}district_IN_{admin1}_{admin2}")

        g.add((city_uri, RDF.type, GEO.City))
        g.add((city_uri, GEO.name, Literal(name)))

        if latitude and longitude:
            g.add((city_uri, GEO.lat, Literal(latitude, datatype=XSD.float)))
            g.add((city_uri, GEO.long, Literal(longitude, datatype=XSD.float)))

        if population.isdigit():
            g.add((city_uri, GEO.population, Literal(int(population), datatype=XSD.integer)))

        g.add((city_uri, GEO.inState, state_uri))
        g.add((city_uri, GEO.inDistrict, district_uri))

        city_count += 1

print(f"✔ Cities written: {city_count}")
g.serialize(destination=OUTPUT_FILE, format="turtle")
print(f"✔ File saved at: {OUTPUT_FILE}")
