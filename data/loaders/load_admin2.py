import os

INPUT_FILE = "../data/admin2Codes.txt"
OUTPUT_FILE = "../data/output/districts_IN.ttl"

os.makedirs("../data/output", exist_ok=True)

district_count = 0

with open(INPUT_FILE, "r", encoding="utf-8") as fin, \
     open(OUTPUT_FILE, "w", encoding="utf-8") as fout:

    fout.write("@prefix geo: <http://example.org/geo#> .\n\n")

    for line in fin:
        parts = line.strip().split("\t")
        if len(parts) < 2:
            continue

        code, name = parts[0], parts[1]

        # Format: IN.KA.560
        if not code.startswith("IN."):
            continue

        _, state, district = code.split(".")

        district_uri = f"geo:district_IN_{state}_{district}"
        state_uri = f"geo:state_IN_{state}"

        fout.write(f"{district_uri} a geo:District ;\n")
        fout.write(f'    geo:name "{name}" ;\n')
        fout.write(f"    geo:inState {state_uri} .\n\n")

        district_count += 1

print(f"✔ Districts written (India only): {district_count}")
print(f"✔ Output: {OUTPUT_FILE}")
