from langchain_core.documents import Document

from app.rag.ingest import get_vectorstore


def retrieve_documents(query: str, k: int = 4) -> list[Document]:
    vectorstore = get_vectorstore()
    try:
        return vectorstore.similarity_search(query, k=k)
    except Exception:
        return []


def format_retrieved_context(docs: list[Document]) -> str:
    if not docs:
        return "No relevant documents found in the knowledge base."
    parts = []
    for idx, doc in enumerate(docs, start=1):
        source = doc.metadata.get("source", "unknown")
        parts.append(f"[{idx}] Source: {source}\n{doc.page_content}")
    return "\n\n".join(parts)
