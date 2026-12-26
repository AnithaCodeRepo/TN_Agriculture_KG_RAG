
import json
import csv
from pathlib import Path
from collections import Counter

JSON_FILE = Path("scraped_data/tn_agriculture_schemes.json")
CSV_FILE = Path("scraped_data/tn_agriculture_schemes.csv")

with open(JSON_FILE, "r", encoding="utf-8") as f:
    schemes = json.load(f)

print("\n========== DATA VALIDATION ==========")

print("Total JSON records:", len(schemes))

# Check duplicate IDs
ids = [s["scheme_id"] for s in schemes]
duplicate_ids = [
    key for key, count in Counter(ids).items()
    if count > 1
]

# Check duplicate names
names = [s["scheme_name"].strip().lower() for s in schemes]
duplicate_names = [
    key for key, count in Counter(names).items()
    if count > 1
]

# Check missing information
missing_titles = sum(
    not s.get("scheme_name", "").strip()
    for s in schemes
)

missing_urls = sum(
    not s.get("source_url", "").strip()
    for s in schemes
)

missing_departments = sum(
    not s.get("concerned_department", "").strip()
    for s in schemes
)

missing_descriptions = sum(
    not s.get("description", "").strip()
    for s in schemes
)

print("\n1. DUPLICATE CHECK")
print("Duplicate IDs:", duplicate_ids)
print("Duplicate scheme names:", duplicate_names)

print("\n2. MISSING FIELD CHECK")
print("Missing scheme titles:", missing_titles)
print("Missing source URLs:", missing_urls)
print("Missing departments:", missing_departments)
print("Missing descriptions:", missing_descriptions)

print("\n3. DEPARTMENT DISTRIBUTION")

departments = Counter(
    s.get("concerned_department", "UNKNOWN")
    for s in schemes
)

for department, count in departments.items():
    print(department, ":", count)

print("\n4. EXTRACTION STATUS")

statuses = Counter(
    s.get("detail_status", "UNKNOWN")
    for s in schemes
)

for status, count in statuses.items():
    print(status, ":", count)

# Check CSV record count
with open(CSV_FILE, "r", encoding="utf-8-sig") as f:
    csv_records = list(csv.DictReader(f))

print("\n5. FILE CONSISTENCY")
print("JSON records:", len(schemes))
print("CSV records:", len(csv_records))

# Display three sample records
print("\n6. SAMPLE SCHEMES")

for scheme in schemes[:3]:
    print("\nScheme:", scheme["scheme_name"])
    print("Department:", scheme["concerned_department"])
    print("Funding:", scheme["funding_pattern"])
    print("Beneficiaries:", scheme["beneficiaries"])
    print("Description:", scheme["description"][:250])
    print("Source:", scheme["source_url"])

print("\n========== VALIDATION COMPLETE ==========")
