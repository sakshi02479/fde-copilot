import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

print("API key loaded:", bool(os.getenv("GOOGLE_API_KEY")))
print("Testing Gemini...")

model = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
    max_retries=0,
    timeout=30,
)

try:
    response = model.invoke("Reply with just the word: SUCCESS")
    print("Gemini response:", response.content)
except Exception as error:
    print("Gemini test failed:")
    print(repr(error))