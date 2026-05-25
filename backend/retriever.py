"""Vector store + retriever — supports ChromaDB or Pinecone behind a single interface.

Pick the backend with VECTOR_STORE=chroma|pinecone in .env. Both expose:
    - count
    - reset()
    - ingest(docs) / ingest_if_empty() / reload()
    - similarity_search(query, k)
    - search_in_project(query, project_name, k)
    - all_project_names()
    - health()
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from typing import Any

from langchain_core.documents import Document

from config import get_settings
from document_loader import load_documents
from embeddings import get_embeddings


log = logging.getLogger("rag-chatbot.retriever")

COLLECTION_NAME = "portfolio_projects"


# ─────────────────────────────────────────────────────────────────────────────
# Shared interface
# ─────────────────────────────────────────────────────────────────────────────


class BasePortfolioRetriever(ABC):
    @property
    @abstractmethod
    def count(self) -> int: ...

    @abstractmethod
    def reset(self) -> None: ...

    @abstractmethod
    def ingest(self, docs: list[Document]) -> int: ...

    def ingest_if_empty(self) -> int:
        if self.count > 0:
            return 0
        return self.ingest(load_documents())

    def reload(self) -> int:
        self.reset()
        return self.ingest(load_documents())

    @abstractmethod
    def similarity_search(self, query: str, k: int | None = None) -> list[tuple[Document, float]]: ...

    @abstractmethod
    def search_in_project(
        self, query: str, project_name: str, k: int | None = None
    ) -> list[tuple[Document, float]]: ...

    @abstractmethod
    def all_project_names(self) -> list[str]: ...

    def health(self) -> dict[str, Any]:
        try:
            return {"vector_store_ok": True, "doc_count": self.count}
        except Exception as e:
            return {"vector_store_ok": False, "doc_count": 0, "error": str(e)}


# ─────────────────────────────────────────────────────────────────────────────
# ChromaDB backend (local, file-backed)
# ─────────────────────────────────────────────────────────────────────────────


class ChromaPortfolioRetriever(BasePortfolioRetriever):
    def __init__(self) -> None:
        from langchain_chroma import Chroma

        settings = get_settings()
        settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self._store = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=get_embeddings(),
            persist_directory=str(settings.chroma_persist_dir.resolve()),
        )
        self._settings = settings

    @property
    def count(self) -> int:
        try:
            return self._store._collection.count()
        except Exception:
            return 0

    def reset(self) -> None:
        try:
            self._store.reset_collection()
        except Exception:
            ids = self._store._collection.get().get("ids", [])
            if ids:
                self._store._collection.delete(ids=ids)

    def ingest(self, docs: list[Document]) -> int:
        if not docs:
            return 0
        self._store.add_documents(docs)
        return len(docs)

    def similarity_search(self, query: str, k: int | None = None) -> list[tuple[Document, float]]:
        k = k or self._settings.top_k_results
        return self._store.similarity_search_with_relevance_scores(query, k=k)

    def search_in_project(
        self, query: str, project_name: str, k: int | None = None
    ) -> list[tuple[Document, float]]:
        k = k or self._settings.top_k_results
        return self._store.similarity_search_with_relevance_scores(
            query, k=k, filter={"project_name": project_name}
        )

    def all_project_names(self) -> list[str]:
        try:
            data = self._store._collection.get(include=["metadatas"])
            names = {m.get("project_name") for m in (data.get("metadatas") or []) if m}
            return sorted(n for n in names if n)
        except Exception:
            return []

    def health(self) -> dict[str, Any]:
        h = super().health()
        h["backend"] = "chroma"
        return h


# ─────────────────────────────────────────────────────────────────────────────
# Pinecone backend (managed serverless)
# ─────────────────────────────────────────────────────────────────────────────


# OpenAI text-embedding-3-small produces 1536-dim vectors.
PINECONE_DIMENSION = 1536


class PineconePortfolioRetriever(BasePortfolioRetriever):
    def __init__(self) -> None:
        from langchain_pinecone import PineconeVectorStore
        from pinecone import Pinecone, ServerlessSpec

        self._settings = get_settings()
        if not self._settings.pinecone_api_key or self._settings.pinecone_api_key == "your_pinecone_key_here":
            raise RuntimeError(
                "VECTOR_STORE=pinecone but PINECONE_API_KEY is not set. "
                "Sign up at https://pinecone.io and paste the key into .env."
            )

        self._pc = Pinecone(api_key=self._settings.pinecone_api_key)
        self._index_name = self._settings.pinecone_index_name

        existing = {idx.name for idx in self._pc.list_indexes()}
        if self._index_name not in existing:
            log.info("Creating Pinecone index '%s'", self._index_name)
            self._pc.create_index(
                name=self._index_name,
                dimension=PINECONE_DIMENSION,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud=self._settings.pinecone_cloud,
                    region=self._settings.pinecone_region,
                ),
            )
            # wait for the index to be ready
            for _ in range(30):
                desc = self._pc.describe_index(self._index_name)
                if desc.status.get("ready"):
                    break
                time.sleep(2)

        self._index = self._pc.Index(self._index_name)
        self._embeddings = get_embeddings()
        self._store = PineconeVectorStore(
            index=self._index,
            embedding=self._embeddings,
            text_key="text",
        )

    @property
    def count(self) -> int:
        try:
            stats = self._index.describe_index_stats()
            return int(stats.get("total_vector_count", 0))
        except Exception:
            return 0

    def reset(self) -> None:
        try:
            self._index.delete(delete_all=True)
        except Exception as e:
            log.warning("Pinecone reset failed (index may be empty already): %s", e)

    def ingest(self, docs: list[Document]) -> int:
        if not docs:
            return 0
        # Pinecone metadata values must be strings, numbers, bools, or list[str].
        sanitized: list[Document] = []
        for d in docs:
            meta: dict[str, Any] = {}
            for k, v in (d.metadata or {}).items():
                if v is None:
                    continue
                if isinstance(v, (str, int, float, bool)):
                    meta[k] = v
                else:
                    meta[k] = str(v)
            sanitized.append(Document(page_content=d.page_content, metadata=meta))
        self._store.add_documents(sanitized)
        # Pinecone is eventually consistent — give the index a beat to surface counts.
        time.sleep(1)
        return len(sanitized)

    def similarity_search(self, query: str, k: int | None = None) -> list[tuple[Document, float]]:
        k = k or self._settings.top_k_results
        return self._store.similarity_search_with_relevance_scores(query, k=k)

    def search_in_project(
        self, query: str, project_name: str, k: int | None = None
    ) -> list[tuple[Document, float]]:
        k = k or self._settings.top_k_results
        return self._store.similarity_search_with_relevance_scores(
            query, k=k, filter={"project_name": project_name}
        )

    def all_project_names(self) -> list[str]:
        # Pinecone serverless has no efficient "list all metadata" call.
        # Project names come from disk (the canonical source) instead.
        try:
            return sorted({d.metadata.get("project_name", "") for d in load_documents() if d.metadata.get("project_name")})
        except Exception:
            return []

    def health(self) -> dict[str, Any]:
        h = super().health()
        h["backend"] = "pinecone"
        h["index_name"] = self._index_name
        return h


# ─────────────────────────────────────────────────────────────────────────────
# Factory
# ─────────────────────────────────────────────────────────────────────────────


_retriever: BasePortfolioRetriever | None = None


def get_retriever() -> BasePortfolioRetriever:
    global _retriever
    if _retriever is None:
        store = get_settings().vector_store
        if store == "pinecone":
            log.info("Using Pinecone vector store")
            _retriever = PineconePortfolioRetriever()
        else:
            log.info("Using ChromaDB vector store")
            _retriever = ChromaPortfolioRetriever()
    return _retriever


def reset_retriever() -> None:
    global _retriever
    _retriever = None
