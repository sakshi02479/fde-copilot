from rag.document_loader import load_document
from rag.text_splitter import split_text

file_path = "data/uploads/customer_a_api.txt"

content = load_document(file_path)

chunks = split_text(
    text=content,
    chunk_size=200,
    chunk_overlap=40,
)

print(f"Total chunks generated: {len(chunks)}")

for index, chunk in enumerate(chunks, start=1):
    print(f"\n========== CHUNK {index} ==========")
    print(chunk)