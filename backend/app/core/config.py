from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Environment-driven application configuration.

    All secrets (LLM API keys, admin key) live strictly on the backend.
    """

    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AURA — AIEMS Unified Retrieval Assistant API"
    app_env: str = "development"
    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'data' / 'aiems.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # RAG settings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    faiss_index_dir: str = str(BACKEND_ROOT / "data" / "faiss_index")
    knowledge_base_dir: str = str(BACKEND_ROOT / "knowledge_base")
    # Optional path to React homepage data file for real-time website -> chatbot auto-sync
    homepage_data_file: str = str(
        BACKEND_ROOT.parent / "frontend" / "src" / "data" / "homepageData.ts"
    )
    chunk_size: int = 420
    chunk_overlap: int = 0
    top_k: int = 5
    min_similarity_score: float = 0.45

    # LLM settings — defaults to zero-cost retrieval_only mode
    llm_provider: str = "retrieval_only"  # retrieval_only | openai_compatible | gemini
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"

    # Admin login & upload / reindex protection (change in production!)
    admin_username: str = "admin"
    admin_api_key: str = "aiems-dev-admin-key"
    admin_token_ttl_seconds: int = 12 * 60 * 60  # 12 hours

    # Periodic live sync from official https://aiems.edu.in/ pages
    official_site_sync_enabled: bool = True
    official_site_sync_interval_seconds: int = 6 * 60 * 60  # every 6 hours
    official_site_urls: str = ""  # comma-separated override (must stay on aiems.edu.in)

    @property
    def official_site_url_list(self) -> list[str] | None:
        items = [u.strip() for u in self.official_site_urls.split(",") if u.strip()]
        return items or None

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
