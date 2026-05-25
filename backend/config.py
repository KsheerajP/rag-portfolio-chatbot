from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    llm_provider: Literal["openai", "hf"] = "openai"
    vector_store: Literal["chroma", "pinecone"] = "chroma"

    pinecone_api_key: str | None = None
    pinecone_index_name: str = "rag-portfolio-chatbot"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"

    openai_api_key: str | None = None
    llm_model: str = "gpt-3.5-turbo"
    embedding_model: str = "text-embedding-3-small"

    hf_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    hf_llm_model: str = "HuggingFaceH4/zephyr-7b-beta"

    github_pat: str | None = None
    github_username: str = "YOUR_GITHUB_USERNAME"

    chroma_persist_dir: Path = Path("./chroma_db")
    readmes_dir: Path = Path("./data/readmes")
    sqlite_db_path: Path = Path("./chatbot.db")

    top_k_results: int = 5
    similarity_threshold: float = 0.7
    chunk_size: int = 500
    chunk_overlap: int = 50

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=(
            Path(__file__).resolve().parent.parent / ".env",
            Path(__file__).resolve().parent / ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
