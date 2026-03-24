import os

INPUT_FILE = "../data/IN.txt"
OUTPUT_FILE = "../data/output/cities_IN.ttl"

os.makedirs("../data/output", exist_ok=True)

city_count = 0

with open(INPUT_FILE, "r", encoding="utf-8") as fin, \
     open(OUTPUT_FILE, "w", encoding="utf-8") as fout:

    fout.write("@prefix geo: <http://example.org/geo#> .\n")
    fout.write("@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n\n")

    for line in fin:
        parts = line.strip().split("\t")
        if len(parts) < 11:
            continue

        geoname_id = parts[0]
        name = parts[1]
        feature_class = parts[6]
        feature_code = parts[7]
        country_code = parts[8]
        admin1 = parts[10]
        admin2 = parts[11] if len(parts) > 11 else ""

        # ✅ STRICT INDIA FILTER
        if country_code != "IN":
            continue

        # ✅ Only populated places
        if feature_class != "P":
            continue

        city_uri = f"geo:city_{geoname_id}"
        state_uri = f"geo:state_IN_{admin1}"

        fout.write(f"{city_uri} a geo:City ;\n")
        fout.write(f'    geo:name "{name}" ;\n')
        fout.write(f"    geo:inState {state_uri} .\n\n")

        city_count += 1

print(f"✔ Cities written (India only): {city_count}")
print(f"✔ Output: {OUTPUT_FILE}")
