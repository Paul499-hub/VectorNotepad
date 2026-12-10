import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()
ROOT_DIR = Path(__file__).resolve().parents[2]
APP_DIR = Path(__file__).resolve().parents[1]

class Settings:
    def __init__(self):
        self.qdrant_host:str = os.getenv("QDRANT_HOST")
        self.qdrant_port:int = int(os.getenv("QDRANT_PORT"))
        self.qdrant_collection_name = os.getenv("QDRANT_COLLECTION_NAME", "notes")
        self.embedding_model:str = os.getenv("EMBEDDING_MODEL")
        self.qdrant_vector_length:int = int(os.getenv("QDRANT_VECTOR_LENGTH"))
        self.sqlite_db_path:str = os.getenv("SQLITE_DB_PATH") 
        self.reranker_model:str = os.getenv("RERANKER_MODEL")
        self.ai_model:str = os.getenv("AI_MODEL")

settings = Settings()
