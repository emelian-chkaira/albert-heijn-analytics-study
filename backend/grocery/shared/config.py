"""Application settings.

Every value can be overridden with an environment variable of the same name
(upper-cased) or a line in ``backend/.env``. That is how the same code runs on a
laptop with SQLite and in Docker with PostgreSQL.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    database_url: str = f"sqlite:///{BACKEND_DIR / 'data' / 'grocery.db'}"
    artifacts_dir: Path = BACKEND_DIR / "artifacts"
    open_data_dir: Path = BACKEND_DIR / "open_data"
    knowledge_root: Path = BACKEND_DIR.parent   # where README.md and docs/ live
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    models_dir: Path = BACKEND_DIR / "artifacts" / "models"   # downloaded Hugging Face models
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    max_upload_mb: int = 200
    # For a copy on the public internet: nothing can be changed and no paid service is used.
    public_demo: bool = False
    # Folder with the built web pages; when set, the API server serves them too.
    frontend_dir: Path | None = None
    # For small servers: cap what one SQL query may use, and switch off the search model.
    query_memory_limit: str = "2GB"
    query_threads: int = 4
    document_search: bool = True
    # The AI analyst uses Claude when a key is set; without one it uses a rule-based
    # planner that runs offline.
    anthropic_api_key: str | None = None
    llm_model: str = "claude-opus-5-5"
    llm_effort: str = "medium"

    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
