
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

from neo4j_connection import Neo4jConnection, PROJECT_ID

load_dotenv()

# Initialize embedding model
embeddings_model = OpenAIEmbeddings(
    model="text-embedding-3-small"
)

# Test question
question = "What financial assistance is available for farmers?"

print("Question:", question)
print("\nGenerating question embedding...")

query_embedding = embeddings_model.embed_query(question)

print("Embedding dimensions:", len(query_embedding))

# Connect to Neo4j
db = Neo4jConnection()

try:
    db.verify_connection()

    query = """
    CALL db.index.vector.queryNodes(
        'tna_chunk_embedding_index',
        5,
        $embedding
    )
    YIELD node, score

    WHERE node.project_id = $project_id

    RETURN
        node.chunk_id AS chunk_id,
        node.scheme_id AS scheme_id,
        node.scheme_name AS scheme_name,
        node.text AS text,
        node.source_url AS source_url,
        score

    ORDER BY score DESC
    """

    results = db.execute_query(
        query,
        {
            "embedding": query_embedding,
            "project_id": PROJECT_ID
        }
    )

    print("\n========== VECTOR SEARCH RESULTS ==========")

    for i, result in enumerate(results, start=1):

        print(f"\nResult {i}")
        print("Scheme:", result["scheme_name"])
        print("Scheme ID:", result["scheme_id"])
        print("Chunk ID:", result["chunk_id"])
        print("Similarity score:", round(result["score"], 4))
        print("Text:", result["text"])
        print("Source:", result["source_url"])
        print("-" * 60)

    print("\nVector search completed successfully!")

finally:
    db.close()
