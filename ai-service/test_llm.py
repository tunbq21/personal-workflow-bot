import os
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

try:
    print("Testing gemini-3.5-flash with ChatGoogleGenerativeAI...")
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", google_api_key=api_key, api_version="v1alpha")
    res = llm.invoke("Hello")
    print("Success:", res.content)
except Exception as e:
    print("Failed gemini-3.5-flash:", e)

try:
    print("Testing gemini-2.5-flash with ChatGoogleGenerativeAI...")
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=api_key)
    res = llm.invoke("Hello")
    print("Success:", res.content)
except Exception as e:
    print("Failed gemini-2.5-flash:", e)
