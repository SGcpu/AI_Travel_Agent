import os
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()
class Settings:
    PROJECT_NAME: str = "AI Indian Railways Travel Agent Backend"
    VERSION: str = "1.0.0"
    

    # Project directories relative to this file
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    CACHE_DIR: str = os.path.join(BASE_DIR, "cache", "cache_storage")
    AVIATIONSTACK_API_KEY: str = os.getenv("AVIATIONSTACK_API_KEY", "")
    AVIATIONSTACK_BASE_URL: str = os.getenv("AVIATIONSTACK_BASE_URL", "http://api.aviationstack.com/v1")
    MOCK_AVIATIONSTACK: bool = os.getenv("MOCK_AVIATIONSTACK", "true").lower() == "true"

        # RAG settings
    PROJECT_ROOT: str = os.path.dirname(BASE_DIR)
    RAG_DATA_DIR: str = os.path.join(PROJECT_ROOT, "data", "air_india_pdfs")
    RAG_STORAGE_DIR: str = os.path.join(BASE_DIR, "rag", "storage")
    RAG_CHROMA_DIR: str = os.path.join(RAG_STORAGE_DIR, "chroma")
    RAG_BM25_PATH: str = os.path.join(RAG_STORAGE_DIR, "bm25_index.pkl")
    RAG_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    RAG_RERANK_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    
settings = Settings()

def get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        api_key=os.getenv("GEMINI_API_KEY"),
    )