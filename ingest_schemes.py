
import json
import re
from pathlib import Path

from neo4j_connection import Neo4jConnection


# Configuration
JSON_FILE = Path("scraped_data/tn_agriculture_schemes.json")
PROJECT_ID = "TN_AGRICULTURE_KG"

EXPECTED_DEPARTMENT = "Agriculture - Farmers Welfare Department"


def load_schemes():
    """Load and validate scraped scheme records."""

    if not JSON_FILE.exists():
        raise FileNotFoundError(f"File not found: {JSON_FILE}")

    with open(JSON_FILE, "r", encoding="utf-8") as file:
        schemes = json.load(file)

    if not schemes:
        raise ValueError("No schemes found in JSON file.")

    for scheme in schemes:
        if scheme.get("detail_status") != "SUCCESS":
            raise ValueError(
                f"Scheme requires review: {scheme.get('scheme_name')}"
            )

        if scheme.get("concerned_department") != EXPECTED_DEPARTMENT:
            raise ValueError(
                f"Unexpected department: {scheme.get('scheme_name')}"
            )

    print(f"Validated {len(schemes)} scheme records.")
    return schemes


def prepare_districts(schemes):
    """Extract districts only from the official district field."""

    districts = []

    for scheme in schemes:

        raw_districts = scheme.get("concerned_district", "")

        if not raw_districts.strip():
            continue

        for district in re.split(r"[,;]", raw_districts):

            district = district.strip()

            if district:
                districts.append({
                    "scheme_id": scheme["scheme_id"],
                    "district": district
                })

    return districts


def ingest_schemes(db, schemes):

    query = """
    UNWIND $schemes AS row

    MERGE (s:TNA_Scheme {scheme_id: row.scheme_id})
    SET s += row
    SET s.project_id = $project_id

    MERGE (d:TNA_Department {
        project_id: $project_id,
        name: row.concerned_department
    })

    MERGE (d)-[:HAS_SCHEME]->(s)

    FOREACH (_ IN
        CASE
            WHEN trim(coalesce(row.beneficiaries, '')) <> ''
            THEN [1]
            ELSE []
        END |
        MERGE (b:TNA_Beneficiary {
            project_id: $project_id,
            name: trim(row.beneficiaries)
        })
        MERGE (s)-[:TARGETS]->(b)
    )

    FOREACH (_ IN
        CASE
            WHEN trim(coalesce(row.benefit_type, '')) <> ''
            THEN [1]
            ELSE []
        END |
        MERGE (bt:TNA_Benefit {
            project_id: $project_id,
            name: trim(row.benefit_type)
        })
        MERGE (s)-[:PROVIDES]->(bt)
    )

    RETURN count(s) AS processed
    """

    result = db.execute_query(
        query,
        {
            "schemes": schemes,
            "project_id": PROJECT_ID
        }
    )

    return result


def ingest_districts(db, schemes):

    districts = prepare_districts(schemes)

    if not districts:
        print("No official district entries found. Skipping district nodes.")
        return

    query = """
    UNWIND $districts AS row

    MATCH (s:TNA_Scheme {
        scheme_id: row.scheme_id,
        project_id: $project_id
    })

    MERGE (d:TNA_District {
        project_id: $project_id,
        name: row.district
    })

    MERGE (s)-[:AVAILABLE_IN]->(d)

    RETURN count(d) AS processed
    """

    db.execute_query(
        query,
        {
            "districts": districts,
            "project_id": PROJECT_ID
        }
    )

    print("District relationships processed:", len(districts))


def verify_graph(db):

    query = """
    MATCH (n)
    WHERE n.project_id = $project_id

    RETURN labels(n) AS node_labels,
           count(n) AS total
    ORDER BY node_labels
    """

    results = db.execute_query(
        query,
        {"project_id": PROJECT_ID}
    )

    print("\n========== GRAPH NODE SUMMARY ==========")

    for record in results:
        print(record["node_labels"], ":", record["total"])

    relationship_query = """
    MATCH (a)-[r]->(b)
    WHERE a.project_id = $project_id
      AND b.project_id = $project_id

    RETURN type(r) AS relationship,
           count(r) AS total
    ORDER BY relationship
    """

    relationships = db.execute_query(
        relationship_query,
        {"project_id": PROJECT_ID}
    )

    print("\n========== RELATIONSHIP SUMMARY ==========")

    for record in relationships:
        print(record["relationship"], ":", record["total"])


def main():

    db = Neo4jConnection()

    try:

        print("Connecting to Neo4j Aura...")
        db.verify_connection()

        schemes = load_schemes()

        print("\nStarting scheme ingestion...")

        result = ingest_schemes(db, schemes)
        print("Schemes processed:", result)

        print("\nCreating district relationships...")
        ingest_districts(db, schemes)

        verify_graph(db)

        print("\nGraph ingestion completed successfully!")

    except Exception as error:

        print("\nINGESTION ERROR:", str(error))
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
