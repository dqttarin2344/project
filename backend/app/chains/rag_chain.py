"""RAG chain that answers questions about past digests."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from app.agents.llm import get_default_llm
from app.retrievers.chroma_store import get_retriever, similarity_search_with_score


RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful AI research analyst. Answer the user's question "
            "using ONLY the provided context. Cite sources by their titles. "
            "If the context is not relevant, say you do not know.",
        ),
        (
            "human",
            "Context:\n{context}\n\nQuestion: {question}",
        ),
    ]
)


def _format_docs(docs: List[Document]) -> str:
    lines = []
    for doc in docs:
        title = doc.metadata.get("title", "Untitled")
        url = doc.metadata.get("url", "")
        date = doc.metadata.get("date", "")
        lines.append(f"- ({date}) {title} [{url}]\n  {doc.page_content}")
    return "\n\n".join(lines) if lines else "(no context)"


def build_rag_chain(k: int = 5, filters: Optional[Dict[str, Any]] = None):
    """Return a runnable chain producing a string answer."""

    retriever = get_retriever(k=k, filters=filters)
    llm = get_default_llm()

    return (
        {
            "context": retriever | RunnableLambda(_format_docs),
            "question": RunnablePassthrough(),
        }
        | RAG_PROMPT
        | llm
        | StrOutputParser()
    )


def search(
    query: str,
    k: int = 5,
    filters: Optional[Dict[str, Any]] = None,
    answer: bool = False,
) -> Dict[str, Any]:
    """Run a similarity search and optionally produce an LLM answer."""

    results = similarity_search_with_score(query, k=k, filters=filters)
    hits = [
        {
            "content": doc.page_content,
            "metadata": dict(doc.metadata),
            "score": float(score),
        }
        for doc, score in results
    ]
    payload: Dict[str, Any] = {"query": query, "results": hits}
    if answer:
        chain = build_rag_chain(k=k, filters=filters)
        try:
            payload["answer"] = chain.invoke(query)
        except Exception as exc:  # noqa: BLE001 - LLM optional
            payload["answer"] = None
            payload["answer_error"] = str(exc)
    return payload
