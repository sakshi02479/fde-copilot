
from rag.qa import FDEKnowledgeAssistant

assistant = FDEKnowledgeAssistant()

question = "Why is Customer A's API integration blocked?"

result = assistant.ask(question)

print("\n========== FDE KNOWLEDGE ASSISTANT ==========\n")

print("Question:", question)

print("\nAnswer:")
print(result["answer"])

print("\nSources:")
for source in result["sources"]:
    print("-", source)
