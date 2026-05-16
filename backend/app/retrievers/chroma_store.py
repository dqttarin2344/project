"""ChromaDB vector store wrapper using sentence-transformers embeddings."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Optional

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from app.config import get_settings
from app.utils.logger import setup_logger

logger = setup_logger("chroma_store")


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Return a cached embedding function backed by sentence-transformers."""

    settings = get_settings()
    logger.info("Loading embeddings model: %s", settings.embeddings_model)
    return HuggingFaceEmbeddings(
        model_name=settings.embeddings_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    """Return a cached Chroma vector store instance."""

    settings = get_settings()
    persist_dir = str(settings.chroma_persist_path)
    logger.info(
        "Initializing Chroma collection=%s persist_dir=%s",
        settings.chroma_collection_name,
        persist_dir,
    )
    return Chroma(
        collection_name=settings.chroma_collection_name,
        embedding_function=get_embeddings(),
        persist_directory=persist_dir,
    )


def get_retriever(k: int = 5, filters: Optional[Dict[str, Any]] = None):
    """Return a retriever bound to the cached vector store."""

    search_kwargs: Dict[str, Any] = {"k": k}
    if filters:
        search_kwargs["filter"] = filters
    return get_vectorstore().as_retriever(search_kwargs=search_kwargs)


def _flatten_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Chroma metadata values must be primitives. Coerce lists/dicts to strings."""

    cleaned: Dict[str, Any] = {}
    for key, value in metadata.items():
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            cleaned[key] = value
        elif isinstance(value, list):
            cleaned[key] = ", ".join(str(v) for v in value)
        else:
            cleaned[key] = str(value)
    return cleaned


def add_items(items: List[Dict[str, Any]]) -> int:
    """Embed and add items into the vector store. Returns count added."""

    if not items:
        return 0

    documents: List[Document] = []
    ids: List[str] = []
    for item in items:
        text_parts = [item.get("title", ""), item.get("summary") or item.get("abstract") or ""]
        text = "\n\n".join(part for part in text_parts if part).strip()
        if not text:
            continue
        metadata = _flatten_metadata(
            {
                "id": item.get("id"),
                "title": item.get("title"),
                "url": item.get("url"),
                "source": item.get("source"),
                "date": item.get("published_date") or item.get("date"),
                "category": item.get("category")
                or (item.get("categories") if item.get("categories") else None),
            }
        )
        documents.append(Document(page_content=text, metadata=metadata))
        ids.append(item["id"])

    if not documents:
        return 0

    vectorstore = get_vectorstore()
    vectorstore.add_documents(documents, ids=ids)
    logger.info("Added %d documents to Chroma", len(documents))
    return len(documents)


def similarity_search_with_score(
    query: str,
    k: int = 5,
    filters: Optional[Dict[str, Any]] = None,
) -> List[tuple[Document, float]]:
    """Search Chroma and return (document, score) tuples."""

    vectorstore = get_vectorstore()
    if filters:
        return vectorstore.similarity_search_with_score(query, k=k, filter=filters)
    return vectorstore.similarity_search_with_score(query, k=k)


def health_check() -> str:
    """Return a short health string for Chroma."""

    try:
        vectorstore = get_vectorstore()
        count = vectorstore._collection.count()  # type: ignore[attr-defined]
        return f"ok ({count} docs)"
    except Exception as exc:  # noqa: BLE001 - depends on backend
        return f"error: {exc}"
