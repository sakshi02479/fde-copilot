
from pathlib import Path

from rag.document_loader import load_document
from rag.text_splitter import split_text
from rag.vector_store import FDEVectorStore


file_path = "data/uploads/customer_a_api.txt"

content = load_document(file_path)

chunks = split_text(
    text=content,
    chunk_size=200,
    chunk_overlap=40
)

store = FDEVectorStore()

count = store.add_documents(
    chunks=chunks,
    source=Path(file_path).stem
)

print(f"Documents indexed: {count}")

query = "Why is API authentication failing?"

results = store.search(query, top_k=3)

print("\n========== SEARCH RESULTS ==========\n")

for index, document in enumerate(results["documents"][0], start=1):
    print(f"Result {index}:")
    print(document)
    print("Metadata:", results["metadatas"][0][index - 1])
    print("-" * 50)
