from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_name: str = "Healthcare AI Assistant"
    debug: bool = True

    database_url: str = "sqlite:///./healthcare.db"
    chroma_persist_dir: str = "./chroma_data"

    # Azure OpenAI (preferred)
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = "gpt-4o-mini"
    azure_openai_api_version: str = "2024-02-15-preview"

    # Standard OpenAI (fallback)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    knowledge_base_dir: str = "../knowledge_base"
    upload_dir: str = "./uploads"

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def llm_configured(self) -> bool:
        return bool(
            (self.azure_openai_endpoint and self.azure_openai_api_key)
            or self.openai_api_key
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_knowledge_base_path() -> Path:
    base = Path(__file__).resolve().parent.parent
    settings = get_settings()
    kb = Path(settings.knowledge_base_dir)
    if not kb.is_absolute():
        kb = (base / kb).resolve()
    return kb
