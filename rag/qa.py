import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from rag.retriever import FDERetriever

load_dotenv()


class FDEKnowledgeAssistant:
    """RAG assistant answering technical FDE questions with source citations."""

    def __init__(self):
        self.retriever = FDERetriever()

        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            max_retries=2,
            timeout=60,
            max_output_tokens=500,
        )

    def ask(
        self,
        question: str,
        customer: str | None = None,
        doc_type: str | None = None,
    ) -> dict:
        """Retrieve matching context (optionally scoped) and generate a grounded answer."""
        documents = self.retriever.retrieve(
            query=question,
            top_k=3,
            customer=customer,
            doc_type=doc_type,
        )

        if not documents:
            return {
                "answer": "I couldn't find relevant information in the available documents.",
                "sources": [],
            }

        context = "\n\n".join(
            f"Source: {doc['source']} (Customer: {doc['customer']}, Type: {doc['doc_type']})\n{doc['content']}"
            for doc in documents
        )

        prompt = f"""
You are an AI knowledge assistant for a Forward Deployed Engineer.

Answer the question using ONLY the provided context.

Rules:
1. Do not invent facts or assumptions.
2. If the context does not contain the answer, clearly say so.
3. Give a concise and actionable answer.
4. Mention relevant blockers and next steps when available.

Context:
{context}

Question:
{question}

Answer:
"""

        response = self.llm.invoke(prompt)

        answer = response.content

        if isinstance(answer, list):
            answer = "\n".join(
                item["text"]
                for item in answer
                if isinstance(item, dict) and "text" in item
            )

        return {
            "answer": answer,
            "sources": sorted({
                doc["source"] for doc in documents
            }),
        }
