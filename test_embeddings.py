
from rag.document_loader import load_document
from rag.text_splitter import split_text
from rag.embedding import get_embedding_model


content = load_document(
    "data/uploads/customer_a_api.txt"
)

chunks = split_text(
    text=content,
    chunk_size=200,
    chunk_overlap=40,
)

embedding_model = get_embedding_model()

vectors = embedding_model.embed_documents(chunks)

print("Total chunks:", len(chunks))
print("Total embeddings:", len(vectors))

for index, vector in enumerate(vectors, start=1):
    print(f"\nChunk {index}")
    print("Vector dimensions:", len(vector))
    print("First 5 values:", vector[:5])
