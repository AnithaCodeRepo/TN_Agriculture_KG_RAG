
from neo4j_connection import Neo4jConnection, PROJECT_ID


def retrieve_scheme_details(keyword=None):

    db = Neo4jConnection()

    try:
        db.verify_connection()

        query = """
        MATCH (s:TNA_Scheme {
            project_id: $project_id
        })

        OPTIONAL MATCH (d:TNA_Department)-[:HAS_SCHEME]->(s)
        WHERE d.project_id = $project_id

        OPTIONAL MATCH (s)-[:TARGETS]->(b:TNA_Beneficiary)
        WHERE b.project_id = $project_id

        OPTIONAL MATCH (s)-[:PROVIDES]->(bt:TNA_Benefit)
        WHERE bt.project_id = $project_id

        WITH s,
             collect(DISTINCT d.name) AS departments,
             collect(DISTINCT b.name) AS beneficiaries,
             collect(DISTINCT bt.name) AS benefits

        WHERE $keyword IS NULL
           OR toLower(coalesce(s.scheme_name, ''))
              CONTAINS toLower($keyword)
           OR toLower(coalesce(s.description, ''))
              CONTAINS toLower($keyword)
           OR toLower(coalesce(s.funding_pattern, ''))
              CONTAINS toLower($keyword)

        RETURN
            s.scheme_id AS scheme_id,
            s.scheme_name AS scheme_name,
            departments,
            beneficiaries,
            benefits,
            s.funding_pattern AS funding_pattern,
            s.description AS description,
            s.how_to_avail AS how_to_avail,
            s.source_url AS source_url

        ORDER BY scheme_name
        LIMIT 20
        """

        results = db.execute_query(
            query,
            {
                "project_id": PROJECT_ID,
                "keyword": keyword
            }
        )

        return results

    finally:
        db.close()


# --------------------------------------------------
# Test graph retrieval
# --------------------------------------------------

if __name__ == "__main__":

    search_keyword = "seed"

    print("========== GRAPH RETRIEVAL TEST ==========")
    print("Search keyword:", search_keyword)

    results = retrieve_scheme_details(search_keyword)

    print("\nMatching schemes:", len(results))

    for index, scheme in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Scheme:", scheme["scheme_name"])
        print("Scheme ID:", scheme["scheme_id"])
        print("Department:", scheme["departments"])
        print("Beneficiaries:", scheme["beneficiaries"])
        print("Benefits:", scheme["benefits"])
        print("Funding:", scheme["funding_pattern"])
        print("Description:", scheme["description"])
        print("Source:", scheme["source_url"])

        print("-" * 60)

    print("\nGraph retrieval completed successfully!")
