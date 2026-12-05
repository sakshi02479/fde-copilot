from pathlib import Path

from rag.document_loader import load_document
from rag.text_splitter import split_text
from rag.vector_store import FDEVectorStore


class FDERetriever:
    """Retriever backed by ChromaDB with metadata-aware ingestion and search."""

    def __init__(self):
        self.vector_store = FDEVectorStore()
        self._ensure_sample_documents_indexed()

    def _ensure_sample_documents_indexed(self):
        # Backfill metadata for pre-existing sample chunks if missing.
        if self.vector_store.collection.count() > 0:
            existing = self.vector_store.collection.get(
                where={"source": "customer_a_api"},
                include=["metadatas"],
            )
            ids = existing.get("ids") or []
            metadatas = existing.get("metadatas") or []
            if ids and metadatas and "customer" not in (metadatas[0] or {}):
                updated_metas = [
                    {
                        **(meta or {}),
                        "customer": "Customer A",
                        "doc_type": "runbook",
                    }
                    for meta in metadatas
                ]
                self.vector_store.collection.update(
                    ids=ids,
                    metadatas=updated_metas,
                )
            return

        project_root = Path(__file__).resolve().parent.parent
        sample_file = (
            project_root / "data" / "uploads" / "customer_a_api.txt"
        )

        if not sample_file.exists():
            print(f"Sample document not found: {sample_file}")
            return

        count = self.ingest_file(
            file_path=str(sample_file),
            source=sample_file.stem,
            customer="Customer A",
            doc_type="runbook",
        )
        if count:
            print(f"Indexed {count} sample document chunks.")

    def ingest_file(
        self,
        file_path: str,
        source: str | None = None,
        customer: str = "General",
        doc_type: str = "general",
    ) -> int:
        """Load, chunk, and index a file (.txt, .md, .pdf) into ChromaDB."""
        text = load_document(file_path)
        chunks = split_text(text)
        if not chunks:
            return 0

        source_name = source or Path(file_path).stem
        return self.vector_store.add_documents(
            chunks=chunks,
            source=source_name,
            customer=customer,
            doc_type=doc_type,
        )

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        customer: str | None = None,
        doc_type: str | None = None,
    ) -> list[dict]:
        """Retrieve relevant document chunks, optionally filtered by metadata."""
        results = self.vector_store.search(
            query=query,
            top_k=top_k,
            customer=customer,
            doc_type=doc_type,
        )

        retrieved_documents = []
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for document, metadata, distance in zip(
            documents, metadatas, distances
        ):
            meta = metadata or {}
            retrieved_documents.append({
                "content": document,
                "source": meta.get("source", "unknown"),
                "customer": meta.get("customer", "General"),
                "doc_type": meta.get("doc_type", "general"),
                "chunk_index": meta.get("chunk_index"),
                "distance": distance,
            })

        return retrieved_documents
