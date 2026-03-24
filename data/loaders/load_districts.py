import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_FILE = os.path.join(BASE_DIR, "admin2Codes.txt")
OUTPUT_FILE = os.path.join(BASE_DIR, "output", "districts.ttl")

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

PREFIX = """@prefix geo: <http://example.org/geo#> .

"""

count = 0

with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
    out.write(PREFIX)

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            cols = line.strip().split("\t")
            if len(cols) < 4:
                continue

            code = cols[0]            # IN.28.722
            name = cols[1]            # Kolkata
            country, admin1, admin2 = code.split(".")

            if country != "IN":
                continue

            state_uri = f"geo:state_IN_{admin1}"
            district_uri = f"geo:district_IN_{admin1}_{admin2}"

            out.write(f"""{district_uri} a geo:District ;
    geo:name "{name}" ;
    geo:inState {state_uri} ;
    geo:countryCode "IN" .

""")
            count += 1

print("✔ Districts written:", count)
