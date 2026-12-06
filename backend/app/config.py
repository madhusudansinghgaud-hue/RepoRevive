import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings

# Resolve paths relative to this file so the app can be started from either the
# repository root or the backend directory.
BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    PROJECT_NAME: str = "RepoRevive"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment & Paths
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", "data")).resolve()
    
    # Database
    DATABASE_URL: Optional[str] = os.getenv("DATABASE_URL", None)
    # Default async database URL for SQLite if not provided
    @property
    def ASYNC_DATABASE_URL(self) -> str:
        if self.DATABASE_URL:
            if self.DATABASE_URL.startswith("postgresql://"):
                return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
            elif self.DATABASE_URL.startswith("sqlite:///"):
                return self.DATABASE_URL.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
            return self.DATABASE_URL
        sqlite_path = self.DATA_DIR / "reporevive.db"
        return f"sqlite+aiosqlite:///{sqlite_path}"
    
    @property
    def SYNC_DATABASE_URL(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        sqlite_path = self.DATA_DIR / "reporevive.db"
        return f"sqlite:///{sqlite_path}"

    # Redis & Celery
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # Security & JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "reporevive-secret-key-change-in-production-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # External APIs
    GITHUB_TOKEN: Optional[str] = os.getenv("GITHUB_TOKEN", None)
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY", None)
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", None)
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
    
    # AI & Embeddings
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "hash-384")
    
    # CORS (dev origins and the Nginx-served frontend on port 80)
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost",
        "http://127.0.0.1",
    ]
    
    # Docker testing
    PYTHON_TEST_IMAGE: str = os.getenv("PYTHON_TEST_IMAGE", "python:3.12-slim")
    NODE_TEST_IMAGE: str = os.getenv("NODE_TEST_IMAGE", "node:22-slim")
    RUBY_TEST_IMAGE: str = os.getenv("RUBY_TEST_IMAGE", "ruby:3.3-slim")
    
    model_config = {
        # Load backend/.env first, then fall back to the project-root .env used
        # by the documented setup steps (`cp .env.example .env`).
        "env_file": (str(BACKEND_DIR / ".env"), str(PROJECT_ROOT / ".env")),
        "env_file_encoding": "utf-8",
        "extra": "allow"
    }

settings = Settings()
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
