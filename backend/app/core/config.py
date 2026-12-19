from pathlib import Path
from dotenv import dotenv_values
from pydantic_settings import BaseSettings, SettingsConfigDict


_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GROQ_API_KEY: str = ""
    GROQ_API_KEY_FALLBACK: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    CHROMA_DB_PATH: str = "./data/chromadb"
    SQLITE_DB_PATH: str = "./data/vericlause.db"
    UPLOAD_DIR: str = "./data/uploads"

    TOP_K: int = 3
    MAX_REVISION_ROUNDS: int = 2
    CHUNK_SIZE: int = 180
    CHUNK_OVERLAP: int = 30

    MAX_FILE_SIZE_MB: int = 10
    MIN_PAGES: int = 3
    MAX_PAGES: int = 5
    MAX_QUESTION_LENGTH: int = 1000

    FRONTEND_URL: str = "http://localhost:5173"

    def ensure_directories(self) -> None:
        Path(self.CHROMA_DB_PATH).mkdir(parents=True, exist_ok=True)
        Path(self.SQLITE_DB_PATH).parent.mkdir(parents=True, exist_ok=True)
        Path(self.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)


settings = Settings()
# In local development, ensure backend/.env overrides stale inherited shell variables
if _ENV_FILE.exists():
    _file_env = dotenv_values(_ENV_FILE)
    if _file_env.get("GROQ_API_KEY"):
        settings.GROQ_API_KEY = _file_env["GROQ_API_KEY"].strip()
    if _file_env.get("GROQ_API_KEY_FALLBACK"):
        settings.GROQ_API_KEY_FALLBACK = _file_env["GROQ_API_KEY_FALLBACK"].strip()
    if _file_env.get("GROQ_MODEL"):
        settings.GROQ_MODEL = _file_env["GROQ_MODEL"].strip()
