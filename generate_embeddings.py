import os
import json
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

# Load environment variables
load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("OPENAI_API_KEY is missing. Check your .env file.")

# File paths
INPUT_FILE = Path("processed_data/scheme_chunks.json")
OUTPUT_FILE = Path("processed_data/chunk_embeddings.json")

print("Loading scheme chunks...")

with open(INPUT_FILE, "r", encoding="utf-8") as file:
    chunks = json.load(file)

print(f"Total chunks: {len(chunks)}")

# Initialize embedding model
embeddings_model = OpenAIEmbeddings(
    model="text-embedding-3-small"
)

# Extract text
texts = [chunk["text"] for chunk in chunks]

print("\nGenerating OpenAI embeddings...")

# Generate vectors
vectors = embeddings_model.embed_documents(texts)

# Attach vectors to corresponding chunks
for chunk, vector in zip(chunks, vectors):
    chunk["embedding"] = vector

# Save results
with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
    json.dump(chunks, file, ensure_ascii=False)

# Validate
print("\n========== EMBEDDING SUMMARY ==========")
print("Total chunks:", len(chunks))
print("Total embeddings:", len(vectors))
print("Embedding dimensions:", len(vectors[0]) if vectors else 0)
print("Output file:", OUTPUT_FILE)

print("\nFirst chunk ID:", chunks[0]["chunk_id"])
print("First embedding dimensions:", len(chunks[0]["embedding"]))

print("\nEmbedding generation completed!")