from pathlib import Path

from langchain_core.documents import Document
from langchain_milvus import Milvus

from backend.config import get_settings
from backend.services.embedding_service import GeminiRetrievalEmbeddings


def _vector_store_options() -> tuple[str, str, str]:
    settings = get_settings()
    return settings.milvus_uri, settings.milvus_collection, settings.milvus_index_type


def create_policy_vector_store(documents: list[Document]) -> Milvus:
    """Store policy chunks in local Milvus Lite without dropping existing data."""
    if not documents:
        raise ValueError("No policy documents provided.")

    settings = get_settings()
    uri = settings.milvus_uri
    Path(uri).parent.mkdir(parents=True, exist_ok=True)

    required_metadata = ("document_name", "page_number", "chunk_id")
    for document in documents:
        missing = [field for field in required_metadata if field not in document.metadata]
        if missing:
            raise ValueError(f"Document is missing required metadata: {', '.join(missing)}")

    embeddings = GeminiRetrievalEmbeddings()
    return Milvus.from_documents(
        documents=documents,
        embedding=embeddings,
        collection_name=settings.milvus_collection,
        connection_args={"uri": uri},
        index_params={
            "index_type": settings.milvus_index_type,
            "metric_type": settings.milvus_metric_type,
        },
        drop_old=False,
        ids=[document.metadata["chunk_id"] for document in documents],
    )


def get_policy_vector_store() -> Milvus:
    """Reconnect to the configured local policy collection."""
    settings = get_settings()
    uri = settings.milvus_uri
    if not Path(uri).exists():
        raise FileNotFoundError("Milvus database not found. Ingest policy documents first.")

    embeddings = GeminiRetrievalEmbeddings()
    return Milvus(
        embedding_function=embeddings,
        collection_name=settings.milvus_collection,
        connection_args={"uri": uri},
        index_params={
            "index_type": settings.milvus_index_type,
            "metric_type": settings.milvus_metric_type,
        },
    )
