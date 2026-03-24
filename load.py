import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# ---------------- CONFIG ----------------
load_dotenv()
URI = os.getenv("NEO4J_URI", "neo4j://127.0.0.1:7687")
USER = os.getenv("NEO4J_USERNAME", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "")

GEONAMES_FILE = "IN.txt"
BATCH_SIZE = 500
# ----------------------------------------

driver = GraphDatabase.driver(
    URI,
    auth=(USER, PASSWORD),
    max_connection_lifetime=1000,
    max_connection_pool_size=10
)


def create_constraints(tx):
    tx.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Place) REQUIRE p.geonameid IS UNIQUE")
    tx.run("CREATE CONSTRAINT IF NOT EXISTS FOR (s:State) REQUIRE s.code IS UNIQUE")
    tx.run("CREATE CONSTRAINT IF NOT EXISTS FOR (d:District) REQUIRE d.code IS UNIQUE")


def load_places(tx, rows):
    query = """
    UNWIND $rows AS row
    MERGE (p:Place {geonameid: row.geonameid})
    SET p.name = row.name,
        p.latitude = row.lat,
        p.longitude = row.lon,
        p.feature_class = row.fclass,
        p.feature_code = row.fcode,
        p.admin1 = row.admin1,
        p.admin2 = row.admin2
    """
    tx.run(query, rows=rows)


def load_hierarchy(tx, rows):
    query = """
    UNWIND $rows AS row
    MATCH (p:Place {geonameid: row.geonameid})
    MERGE (s:State {code: row.admin1})
    MERGE (d:District {code: row.admin2})
    MERGE (s)-[:HAS_DISTRICT]->(d)
    MERGE (d)-[:HAS_PLACE]->(p)
    """
    tx.run(query, rows=rows)


def main():
    with driver.session() as session:
        session.execute_write(create_constraints)

        batch = []

        with open(GEONAMES_FILE, "r", encoding="utf-8") as f:
            for i, line in enumerate(f, start=1):
                cols = line.strip().split("\t")
                if len(cols) < 19:
                    continue

                row = {
                    "geonameid": int(cols[0]),
                    "name": cols[1],
                    "lat": float(cols[4]),
                    "lon": float(cols[5]),
                    "fclass": cols[6],
                    "fcode": cols[7],
                    "admin1": cols[10],
                    "admin2": cols[11],
                }

                batch.append(row)

                if len(batch) == BATCH_SIZE:
                    session.execute_write(load_places, batch)
                    session.execute_write(load_hierarchy, batch)
                    batch.clear()
                    print(f"✔ Loaded {i} records")

        if batch:
            session.execute_write(load_places, batch)
            session.execute_write(load_hierarchy, batch)

        print("🎉 GeoNames India load completed safely!")


if __name__ == "__main__":
    main()
