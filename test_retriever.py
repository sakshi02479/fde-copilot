
from rag.retriever import FDERetriever

retriever = FDERetriever()

query = "What is blocking the API integration?"

documents = retriever.retrieve(query, top_k=3)

print("\n========== RETRIEVED CONTEXT ==========\n")

for index, document in enumerate(documents, start=1):
    print(f"Result {index}")
    print("Source:", document["source"])
    print("Chunk:", document["chunk_index"])
    print("Distance:", document["distance"])
    print("Content:", document["content"])
    print("-" * 50)
