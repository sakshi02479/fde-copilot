from rag.document_loader import load_document

file_path = "data/uploads/customer_a_api.txt"

content = load_document(file_path)

print("Document loaded successfully!")
print("\nExtracted content:\n")
print(content)