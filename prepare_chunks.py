
import json
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

# --------------------------------------------------
# 1. File paths
# --------------------------------------------------

INPUT_FILE = Path("scraped_data/tn_agriculture_schemes.json")
OUTPUT_DIR = Path("processed_data")
OUTPUT_FILE = OUTPUT_DIR / "scheme_chunks.json"

# --------------------------------------------------
# 2. Chunking configuration
# --------------------------------------------------

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150

# --------------------------------------------------
# 3. Load scraped scheme records
# --------------------------------------------------

print("Loading Tamil Nadu agriculture schemes...")

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    schemes = json.load(file)

print(f"Total schemes loaded: {len(schemes)}")

# --------------------------------------------------
# 4. Initialize LangChain text splitter
# --------------------------------------------------

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", " ", ""]
)

# --------------------------------------------------
# 5. Convert each scheme into readable text
# --------------------------------------------------

def build_scheme_document(scheme):

    fields = [
        ("Scheme Name", "scheme_name"),
        ("Scheme ID", "scheme_id"),
        ("Department", "concerned_department"),
        ("Sponsored By", "sponsored_by"),
        ("Funding Pattern", "funding_pattern"),
        ("Beneficiaries", "beneficiaries"),
        ("Types of Benefits", "benefit_type"),
        ("Income Eligibility", "eligibility_income"),
        ("Minimum Age", "eligibility_age_from"),
        ("Maximum Age", "eligibility_age_to"),
        ("Eligible Community", "eligibility_community"),
        ("Concerned District", "concerned_district"),
        ("Organisation", "organisation_name"),
        ("Associated Scheme", "associated_scheme"),
        ("Introduced On", "introduced_on"),
        ("Validity", "validity"),
        ("Scheme Type", "scheme_type"),
        ("How to Apply", "how_to_avail"),
        ("Description and Eligibility", "description"),
    ]

    lines = []

    for label, field in fields:
        value = scheme.get(field)

        if value is not None and str(value).strip():
            if str(value).strip().lower() not in ["na", "n/a", "-"]:
                lines.append(f"{label}: {str(value).strip()}")

    return "\n".join(lines)


# --------------------------------------------------
# 6. Split documents into chunks
# --------------------------------------------------

all_chunks = []

for scheme in schemes:

    # Process only successfully scraped agriculture schemes
    if scheme.get("detail_status") != "SUCCESS":
        continue

    if scheme.get("department_validation") != "AGRICULTURE":
        continue

    scheme_id = scheme["scheme_id"]

    document_text = build_scheme_document(scheme)

    if not document_text.strip():
        print(f"Warning: Empty document for {scheme_id}")
        continue

    split_texts = text_splitter.split_text(document_text)

    for index, chunk_text in enumerate(split_texts):

        chunk = {
            "chunk_id": f"{scheme_id}_CHUNK_{index + 1}",
            "scheme_id": scheme_id,
            "chunk_index": index + 1,
            "text": chunk_text,
            "metadata": {
                "scheme_name": scheme["scheme_name"],
                "department": scheme["concerned_department"],
                "source_url": scheme["source_url"],
                "source_listing_url": scheme["source_listing_url"]
            }
        }

        all_chunks.append(chunk)

# --------------------------------------------------
# 7. Save generated chunks
# --------------------------------------------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    json.dump(
        all_chunks,
        file,
        indent=2,
        ensure_ascii=False
    )

# --------------------------------------------------
# 8. Validation and summary
# --------------------------------------------------

scheme_ids = {s["scheme_id"] for s in schemes
              if s.get("detail_status") == "SUCCESS"
              and s.get("department_validation") == "AGRICULTURE"}

chunk_ids = [chunk["chunk_id"] for chunk in all_chunks]

print("\n========== CHUNKING SUMMARY ==========")

print(f"Total source schemes: {len(scheme_ids)}")
print(f"Total generated chunks: {len(all_chunks)}")
print(f"Unique chunk IDs: {len(set(chunk_ids))}")
print(f"Duplicate chunk IDs: {len(chunk_ids) - len(set(chunk_ids))}")

print(f"\nChunk size: {CHUNK_SIZE}")
print(f"Chunk overlap: {CHUNK_OVERLAP}")

if all_chunks:
    print(
        f"Average chunk length: "
        f"{sum(len(c['text']) for c in all_chunks) // len(all_chunks)} characters"
    )

print(f"\nOutput file: {OUTPUT_FILE}")

print("\n========== FIRST 3 CHUNK PREVIEWS ==========")

for chunk in all_chunks[:3]:
    print("\nChunk ID:", chunk["chunk_id"])
    print("Scheme:", chunk["metadata"]["scheme_name"])
    print("Source:", chunk["metadata"]["source_url"])
    print("Text:")
    print(chunk["text"])
    print("-" * 60)

print("\nChunk preparation completed!")
