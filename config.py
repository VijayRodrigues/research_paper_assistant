import os
from dataclasses import dataclass
from dotenv import load_dotenv
load_dotenv()
@dataclass(frozen=True)
class Settings:
    llm_provider: str=os.getenv('LLM_PROVIDER','ollama').lower()
    openai_api_key: str=os.getenv('OPENAI_API_KEY','')
    openai_model: str=os.getenv('OPENAI_MODEL','gpt-4o-mini')
    ollama_model: str=os.getenv('OLLAMA_MODEL','llama3.1:8b')
    embedding_model: str=os.getenv('EMBEDDING_MODEL','sentence-transformers/all-MiniLM-L6-v2')
    chroma_path: str=os.getenv('CHROMA_PATH','data/chroma_db')
    chunk_size: int=int(os.getenv('CHUNK_SIZE','500'))
    chunk_overlap: int=int(os.getenv('CHUNK_OVERLAP','100'))
    top_k: int=int(os.getenv('TOP_K','5'))
settings=Settings()
