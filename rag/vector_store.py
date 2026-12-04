
import chromadb
from pathlib import Path

from rag.embedding import get_embedding_model


class FDEVectorStore:

    def __init__(self, persist_directory="data/chroma_db"):
        Path(persist_directory).mkdir(
            parents=True,
            exist_ok=True
        )

        self.client = chromadb.PersistentClient(
            path=persist_directory
        )

        self.collection = self.client.get_or_create_collection(
            name="fde_knowledge",
            metadata={"hnsw:space": "cosine"}
        )

        self.embedding_model = get_embedding_model()

    def add_documents(self, chunks, source):
        if not chunks:
            return 0

        embeddings = self.embedding_model.embed_documents(chunks)

        ids = [
            f"{source}_{index}"
            for index in range(len(chunks))
        ]

        metadatas = [
            {"source": source, "chunk_index": index}
            for index in range(len(chunks))
        ]

        # Upsert avoids duplicate IDs when the same document is indexed again.
        self.collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas
        )

        return len(chunks)

    def search(self, query, top_k=3):
        document_count = self.collection.count()

        if document_count == 0:
            return {
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }

        query_embedding = self.embedding_model.embed_query(query)

        return self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, document_count),
        )
