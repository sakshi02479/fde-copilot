from pathlib import Path

import chromadb

from rag.embedding import get_embedding_model


class FDEVectorStore:
    """ChromaDB-backed vector store with customer and document-type metadata."""

    def __init__(self, persist_directory: str = "data/chroma_db"):
        Path(persist_directory).mkdir(
            parents=True,
            exist_ok=True,
        )

        self.client = chromadb.PersistentClient(
            path=persist_directory
        )

        self.collection = self.client.get_or_create_collection(
            name="fde_knowledge",
            metadata={"hnsw:space": "cosine"},
        )

        self.embedding_model = get_embedding_model()

    def add_documents(
        self,
        chunks: list[str],
        source: str,
        customer: str = "General",
        doc_type: str = "general",
    ) -> int:
        """Embed and upsert document chunks with source, customer, and doc_type metadata."""
        if not chunks:
            return 0

        embeddings = self.embedding_model.embed_documents(chunks)

        ids = [
            f"{source}_{index}"
            for index in range(len(chunks))
        ]

        clean_customer = (customer or "General").strip() or "General"
        clean_doc_type = (doc_type or "general").strip() or "general"

        metadatas = [
            {
                "source": source,
                "chunk_index": index,
                "customer": clean_customer,
                "doc_type": clean_doc_type,
            }
            for index in range(len(chunks))
        ]

        # Remove any stale chunks from an earlier upload with more chunks.
        existing = self.collection.get(where={"source": source})
        if existing and existing.get("ids"):
            self.collection.delete(ids=existing["ids"])

        self.collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        return len(chunks)

    def _build_where_filter(
        self,
        customer: str | None = None,
        doc_type: str | None = None,
    ) -> dict | None:
        clauses = []
        if customer and customer != "All":
            clauses.append({"customer": customer})
        if doc_type and doc_type != "All":
            clauses.append({"doc_type": doc_type})

        if not clauses:
            return None
        if len(clauses) == 1:
            return clauses[0]
        return {"$and": clauses}

    def search(
        self,
        query: str,
        top_k: int = 3,
        customer: str | None = None,
        doc_type: str | None = None,
    ) -> dict:
        """Query similar chunks, optionally filtered by customer and/or doc_type."""
        document_count = self.collection.count()

        if document_count == 0:
            return {
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }

        where_filter = self._build_where_filter(
            customer=customer,
            doc_type=doc_type,
        )

        if where_filter is not None:
            matching = self.collection.get(where=where_filter)
            available = len(matching.get("ids", []))
            if available == 0:
                return {
                    "documents": [[]],
                    "metadatas": [[]],
                    "distances": [[]],
                }
            n_results = min(top_k, available)
        else:
            n_results = min(top_k, document_count)

        query_embedding = self.embedding_model.embed_query(query)

        query_kwargs = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
        }
        if where_filter is not None:
            query_kwargs["where"] = where_filter

        return self.collection.query(**query_kwargs)

    def list_indexed_documents(self) -> list[dict]:
        """Return summary records for each indexed source document."""
        if self.collection.count() == 0:
            return []

        records = self.collection.get(include=["metadatas"])
        grouped: dict[str, dict] = {}

        for meta in records.get("metadatas") or []:
            if not meta:
                continue
            src = meta.get("source", "unknown")
            if src not in grouped:
                grouped[src] = {
                    "source": src,
                    "customer": meta.get("customer", "General"),
                    "doc_type": meta.get("doc_type", "general"),
                    "chunks": 0,
                }
            grouped[src]["chunks"] += 1

        return sorted(grouped.values(), key=lambda item: item["source"].lower())

    def delete_source(self, source: str) -> int:
        """Delete all indexed chunks belonging to a source document."""
        existing = self.collection.get(where={"source": source})
        ids = existing.get("ids", []) if existing else []
        if ids:
            self.collection.delete(ids=ids)
        return len(ids)
