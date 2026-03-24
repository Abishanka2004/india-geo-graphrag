import os

# Absolute path to project/data directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INPUT_FILE = os.path.join(BASE_DIR, "admin1CodesASCII.txt")
OUTPUT_FILE = os.path.join(BASE_DIR, "output", "states.ttl")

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

            code = cols[0]      # IN.28
            name = cols[1]      # West Bengal

            country, admin1 = code.split(".")
            if country != "IN":
                continue

            state_uri = f"geo:state_IN_{admin1}"

            out.write(f"""{state_uri} a geo:State ;
    geo:name "{name}" ;
    geo:countryCode "IN" .

""")
            count += 1

print("✔ States written:", count)
