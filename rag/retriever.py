
from pathlib import Path

from rag.vector_store import FDEVectorStore
from rag.document_loader import load_document
from rag.text_splitter import split_text


class FDERetriever:
    def __init__(self):
        self.vector_store = FDEVectorStore()
        self._ensure_sample_documents_indexed()

    def _ensure_sample_documents_indexed(self):
        # Only bootstrap when the vector database is empty.
        if self.vector_store.collection.count() > 0:
            return

        project_root = Path(__file__).resolve().parent.parent
        sample_file = (
            project_root / "data" / "uploads" / "customer_a_api.txt"
        )

        if not sample_file.exists():
            print(f"Sample document not found: {sample_file}")
            return

        text = load_document(str(sample_file))
        chunks = split_text(text)

        if chunks:
            count = self.vector_store.add_documents(
                chunks,
                source=sample_file.stem,
            )
            print(f"Indexed {count} sample document chunks.")

    def retrieve(self, query: str, top_k: int = 3):
        results = self.vector_store.search(
            query=query,
            top_k=top_k,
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
