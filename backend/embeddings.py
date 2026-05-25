"""Provider-agnostic embedding factory.

Switch between OpenAI and HuggingFace via LLM_PROVIDER env var. Both expose
the same LangChain `Embeddings` interface so the rest of the pipeline doesn't
need to care which one is active.
"""

from __future__ import annotations

from functools import lru_cache

from langchain_core.embeddings import Embeddings

from config import get_settings


@lru_cache(maxsize=1)
def get_embeddings() -> Embeddings:
    """Return the configured embedding model. Cached for the process lifetime."""
    settings = get_settings()

    if settings.llm_provider == "openai":
        if not settings.openai_api_key or settings.openai_api_key == "your_openai_key_here":
            raise RuntimeError(
                "LLM_PROVIDER=openai but OPENAI_API_KEY is not set. "
                "Either set the key or switch LLM_PROVIDER=hf in .env."
            )
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )

    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name=settings.hf_embedding_model,
        encode_kwargs={"normalize_embeddings": True},
    )
