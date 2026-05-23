from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_knowledge_base_path, get_settings
from app.rag.embeddings import get_embeddings


def load_documents(kb_path: Path) -> list:
    documents = []
    if not kb_path.exists():
        return documents

    for path in kb_path.rglob("*"):
        if path.suffix.lower() == ".pdf":
            loader = PyPDFLoader(str(path))
            documents.extend(loader.load())
        elif path.suffix.lower() in {".txt", ".md"}:
            loader = TextLoader(str(path), encoding="utf-8")
            documents.extend(loader.load())
    return documents


def ingest_knowledge_base(force: bool = False) -> Chroma:
    settings = get_settings()
    kb_path = get_knowledge_base_path()
    persist_dir = Path(settings.chroma_persist_dir)
    persist_dir.mkdir(parents=True, exist_ok=True)

    embeddings = get_embeddings()
    if not force and any(persist_dir.iterdir()):
        return Chroma(
            persist_directory=str(persist_dir),
            embedding_function=embeddings,
            collection_name="healthcare_kb",
        )

    documents = load_documents(kb_path)
    if not documents:
        return Chroma(
            persist_directory=str(persist_dir),
            embedding_function=embeddings,
            collection_name="healthcare_kb",
        )

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)
    chunks = splitter.split_documents(documents)

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(persist_dir),
        collection_name="healthcare_kb",
    )
    return vectorstore


def get_vectorstore() -> Chroma:
    settings = get_settings()
    persist_dir = Path(settings.chroma_persist_dir)
    persist_dir.mkdir(parents=True, exist_ok=True)
    return Chroma(
        persist_directory=str(persist_dir),
        embedding_function=get_embeddings(),
        collection_name="healthcare_kb",
    )
