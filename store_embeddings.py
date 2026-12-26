
import json
from pathlib import Path

from neo4j_connection import Neo4jConnection, PROJECT_ID

# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

INPUT_FILE = Path("processed_data/chunk_embeddings.json")
BATCH_SIZE = 20
EXPECTED_DIMENSIONS = 1536

# --------------------------------------------------
# 2. Load embedded chunks
# --------------------------------------------------

print("Loading embedded scheme chunks...")

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    chunks = json.load(file)

print(f"Total chunks loaded: {len(chunks)}")

if not chunks:
    raise ValueError("No chunks found in the input file.")

# --------------------------------------------------
# 3. Validate input data
# --------------------------------------------------

chunk_ids = [chunk["chunk_id"] for chunk in chunks]
scheme_ids = list(set(chunk["scheme_id"] for chunk in chunks))

if len(chunk_ids) != len(set(chunk_ids)):
    raise ValueError("Duplicate chunk IDs detected. Aborting.")

for chunk in chunks:
    if len(chunk.get("embedding", [])) != EXPECTED_DIMENSIONS:
        raise ValueError(
            f"Invalid embedding dimensions: {chunk['chunk_id']}"
        )

    if not chunk.get("text"):
        raise ValueError(f"Empty chunk text: {chunk['chunk_id']}")

print("Input validation successful.")

# --------------------------------------------------
# 4. Prepare Neo4j connection
# --------------------------------------------------

db = Neo4jConnection()

try:
    db.verify_connection()

    # --------------------------------------------------
    # 5. Verify vector index
    # --------------------------------------------------

    index_result = db.execute_query("""
        SHOW VECTOR INDEXES
        YIELD name, state
        WHERE name = 'tna_chunk_embedding_index'
        RETURN name, state
    """)

    if not index_result or index_result[0]["state"] != "ONLINE":
        raise RuntimeError("Agriculture vector index is not ONLINE.")

    print("Vector index verified: ONLINE")

    # --------------------------------------------------
    # 6. Verify all parent schemes exist
    # --------------------------------------------------

    scheme_result = db.execute_query("""
        MATCH (s:TNA_Scheme {project_id: $project_id})
        WHERE s.scheme_id IN $scheme_ids
        RETURN collect(s.scheme_id) AS found_ids
    """, {
        "project_id": PROJECT_ID,
        "scheme_ids": scheme_ids
    })

    found_ids = set(scheme_result[0]["found_ids"])

    missing_ids = set(scheme_ids) - found_ids

    if missing_ids:
        raise ValueError(
            f"Missing scheme nodes in Neo4j: {missing_ids}"
        )

    print(f"Verified parent schemes: {len(found_ids)}")

    # --------------------------------------------------
    # 7. Protect existing project data
    # --------------------------------------------------

    collision_result = db.execute_query("""
        MATCH (c:TNA_Chunk)
        WHERE c.chunk_id IN $chunk_ids
          AND (
              c.project_id IS NULL
              OR c.project_id <> $project_id
          )
        RETURN collect(c.chunk_id) AS conflicts
    """, {
        "chunk_ids": chunk_ids,
        "project_id": PROJECT_ID
    })

    conflicts = collision_result[0]["conflicts"]

    if conflicts:
        raise ValueError(
            f"Chunk ID conflicts with other data: {conflicts}"
        )

    print("Existing chunk ID check successful.")

    # --------------------------------------------------
    # 8. Insert chunks and embeddings in batches
    # --------------------------------------------------

    query = """
    UNWIND $rows AS row

    MATCH (s:TNA_Scheme {
        project_id: $project_id,
        scheme_id: row.scheme_id
    })

    MERGE (c:TNA_Chunk {
        chunk_id: row.chunk_id
    })

    SET c.project_id = $project_id,
        c.scheme_id = row.scheme_id,
        c.chunk_index = row.chunk_index,
        c.text = row.text,
        c.embedding = row.embedding,
        c.scheme_name = row.scheme_name,
        c.department = row.department,
        c.source_url = row.source_url,
        c.source_listing_url = row.source_listing_url

    MERGE (s)-[:HAS_CHUNK]->(c)

    RETURN count(c) AS processed
    """

    total_processed = 0

    print("\nStarting Neo4j ingestion...")

    for start in range(0, len(chunks), BATCH_SIZE):

        batch = chunks[start:start + BATCH_SIZE]

        rows = []

        for chunk in batch:
            metadata = chunk["metadata"]

            rows.append({
                "chunk_id": chunk["chunk_id"],
                "scheme_id": chunk["scheme_id"],
                "chunk_index": chunk["chunk_index"],
                "text": chunk["text"],
                "embedding": chunk["embedding"],
                "scheme_name": metadata["scheme_name"],
                "department": metadata["department"],
                "source_url": metadata["source_url"],
                "source_listing_url": metadata["source_listing_url"]
            })

        result = db.execute_query(
            query,
            {
                "rows": rows,
                "project_id": PROJECT_ID
            }
        )

        processed = result[0]["processed"]
        total_processed += processed

        print(
            f"Batch {start // BATCH_SIZE + 1}: "
            f"{processed} chunks processed"
        )

    # --------------------------------------------------
    # 9. Verify stored graph
    # --------------------------------------------------

    verification = db.execute_query("""
        MATCH (c:TNA_Chunk {project_id: $project_id})
        RETURN
            count(c) AS total_chunks,
            count(c.embedding) AS embedded_chunks,
            min(size(c.embedding)) AS min_dimensions,
            max(size(c.embedding)) AS max_dimensions
    """, {
        "project_id": PROJECT_ID
    })

    stats = verification[0]

    relationship_result = db.execute_query("""
        MATCH (s:TNA_Scheme {project_id: $project_id})
              -[:HAS_CHUNK]->
              (c:TNA_Chunk {project_id: $project_id})
        RETURN count(c) AS total_relationships
    """, {
        "project_id": PROJECT_ID
    })

    print("\n========== NEO4J INGESTION SUMMARY ==========")
    print("Chunks processed:", total_processed)
    print("Total stored chunks:", stats["total_chunks"])
    print("Chunks with embeddings:", stats["embedded_chunks"])
    print("Minimum dimensions:", stats["min_dimensions"])
    print("Maximum dimensions:", stats["max_dimensions"])
    print(
        "Scheme-to-chunk relationships:",
        relationship_result[0]["total_relationships"]
    )

    if (
        stats["total_chunks"] == len(chunks)
        and stats["embedded_chunks"] == len(chunks)
        and stats["min_dimensions"] == EXPECTED_DIMENSIONS
        and stats["max_dimensions"] == EXPECTED_DIMENSIONS
        and relationship_result[0]["total_relationships"] == len(chunks)
    ):
        print("\nSUCCESS: All embeddings stored and verified!")
    else:
        print("\nWARNING: Stored data does not match expected counts.")

finally:
    db.close()
