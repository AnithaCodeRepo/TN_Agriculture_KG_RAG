
import os
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

from neo4j_connection import Neo4jConnection, PROJECT_ID

load_dotenv()


def retrieve_hybrid(question, vector_k=5):
    """
    Hybrid retrieval:
    1. Find relevant chunks using vector similarity.
    2. Expand matching schemes using Neo4j graph relationships.
    """

    db = Neo4jConnection()

    try:
        db.verify_connection()

        # STEP 1: Generate question embedding
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small"
        )

        question_embedding = embeddings.embed_query(question)

        # STEP 2: Retrieve relevant chunks using vector search
        vector_query = """
        CALL db.index.vector.queryNodes(
            'tna_chunk_embedding_index',
            $top_k,
            $embedding
        )
        YIELD node, score

        WHERE node.project_id = $project_id

        RETURN
            node.chunk_id AS chunk_id,
            node.scheme_id AS scheme_id,
            node.scheme_name AS scheme_name,
            node.text AS chunk_text,
            node.source_url AS source_url,
            score

        ORDER BY score DESC
        """

        vector_results = db.execute_query(
            vector_query,
            {
                "top_k": vector_k,
                "embedding": question_embedding,
                "project_id": PROJECT_ID
            }
        )

        print("\nVector matches found:", len(vector_results))

        if not vector_results:
            return []

        # STEP 3: Extract unique scheme IDs
        scheme_ids = list(dict.fromkeys(
            result["scheme_id"]
            for result in vector_results
            if result.get("scheme_id")
        ))

        print("Unique schemes identified:", len(scheme_ids))

        # STEP 4: Expand matching schemes using graph relationships
        graph_query = """
        MATCH (s:TNA_Scheme {
            project_id: $project_id
        })
        WHERE s.scheme_id IN $scheme_ids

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
        """

        graph_results = db.execute_query(
            graph_query,
            {
                "project_id": PROJECT_ID,
                "scheme_ids": scheme_ids
            }
        )

        # STEP 5: Combine vector and graph results
        graph_lookup = {
            item["scheme_id"]: item
            for item in graph_results
        }

        hybrid_results = []
        processed_schemes = set()

        for vector_item in vector_results:

            scheme_id = vector_item.get("scheme_id")

            # Keep only the highest-scoring chunk per scheme
            if not scheme_id or scheme_id in processed_schemes:
                continue

            processed_schemes.add(scheme_id)

            graph_item = graph_lookup.get(scheme_id, {})

            hybrid_results.append({
                "scheme_id": scheme_id,
                "scheme_name": graph_item.get("scheme_name")
                    or vector_item.get("scheme_name"),

                "similarity_score": round(
                    float(vector_item["score"]), 4
                ),

                "matched_chunk": vector_item.get("chunk_text"),

                "departments": graph_item.get("departments", []),
                "beneficiaries": graph_item.get("beneficiaries", []),
                "benefits": graph_item.get("benefits", []),

                "funding_pattern": graph_item.get("funding_pattern"),
                "description": graph_item.get("description"),
                "how_to_avail": graph_item.get("how_to_avail"),

                "source_url": graph_item.get("source_url")
                    or vector_item.get("source_url")
            })

        return hybrid_results

    finally:
        db.close()


if __name__ == "__main__":

    question = (
        "What financial assistance is available "
        "for farmers producing certified seeds?"
    )

    print("========== HYBRID RETRIEVAL TEST ==========")
    print("Question:", question)

    results = retrieve_hybrid(question, vector_k=5)

    print("\n========== HYBRID RETRIEVAL RESULTS ==========")
    print("Total matching schemes:", len(results))

    for index, item in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Scheme:", item["scheme_name"])
        print("Scheme ID:", item["scheme_id"])
        print("Similarity Score:", item["similarity_score"])
        print("Department:", item["departments"])
        print("Beneficiaries:", item["beneficiaries"])
        print("Benefits:", item["benefits"])
        print("Funding:", item["funding_pattern"])
        print("Description:", item["description"])

        print("\nMatched Text:")
        print(item["matched_chunk"])

        print("Official Source:", item["source_url"])
        print("-" * 65)

    print("\nHybrid retrieval completed successfully!")
