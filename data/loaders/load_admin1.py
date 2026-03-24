import os

INPUT_FILE = "../data/admin1CodesASCII.txt"
OUTPUT_FILE = "../data/output/states_IN.ttl"

os.makedirs("../data/output", exist_ok=True)

state_count = 0

with open(INPUT_FILE, "r", encoding="utf-8") as fin, \
     open(OUTPUT_FILE, "w", encoding="utf-8") as fout:

    fout.write("@prefix geo: <http://example.org/geo#> .\n\n")

    for line in fin:
        parts = line.strip().split("\t")
        if len(parts) < 2:
            continue

        code, name = parts[0], parts[1]

    
        if not code.startswith("IN."):
            continue

        admin1 = code.split(".")[1]

        uri = f"geo:state_IN_{admin1}"

        fout.write(f"{uri} a geo:State ;\n")
        fout.write(f'    geo:name "{name}" .\n\n')

        state_count += 1

print(f"✔ States written (India only): {state_count}")
print(f"✔ Output: {OUTPUT_FILE}")
