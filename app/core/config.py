import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()
class Settings:
    PROJECT_NAME: str = "AI Indian Railways Travel Agent Backend"
    VERSION: str = "1.0.0"
    

    # Project directories relative to this file
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    CACHE_DIR: str = os.path.join(BASE_DIR, "cache", "cache_storage")

settings = Settings()

def get_llm():
    return ChatOpenAI(model='openrouter/free',
                    openai_api_key=os.getenv("OPENROUTER_API_KEY"),
                    openai_api_base="https://openrouter.ai/api/v1"
                    )