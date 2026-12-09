from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from backend.config import get_settings


def _create_embedding_model(task_type: str) -> GoogleGenerativeAIEmbeddings:
    """Create a Gemini embedding model for a specific retrieval task."""
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing from the .env file.")

    return GoogleGenerativeAIEmbeddings(
        model=settings.gemini_embedding_model,
        google_api_key=settings.google_api_key,
        task_type=task_type,
        output_dimensionality=settings.embedding_dimensions,
    )


def get_document_embeddings() -> GoogleGenerativeAIEmbeddings:
    return _create_embedding_model("RETRIEVAL_DOCUMENT")


def get_query_embeddings() -> GoogleGenerativeAIEmbeddings:
    return _create_embedding_model("RETRIEVAL_QUERY")


class GeminiRetrievalEmbeddings(Embeddings):
    """LangChain wrapper using Gemini retrieval-specific task types."""

    def __init__(self) -> None:
        self.document_model = get_document_embeddings()
        self.query_model = get_query_embeddings()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.document_model.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self.query_model.embed_query(text)
