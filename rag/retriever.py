
from rag.vector_store import FDEVectorStore


class FDERetriever:

    def __init__(self):
        self.vector_store = FDEVectorStore()

    def retrieve(self, query: str, top_k: int = 3):
        results = self.vector_store.search(
            query=query,
            top_k=top_k
        )

        retrieved_documents = []

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for document, metadata, distance in zip(
            documents, metadatas, distances
        ):
            retrieved_documents.append({
                "content": document,
                "source": metadata.get("source", "unknown"),
                "chunk_index": metadata.get("chunk_index"),
                "distance": distance,
            })

        return retrieved_documents
