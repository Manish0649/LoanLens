
from backend.services.vector_store_service import (
    get_policy_vector_store,
)
from backend.config import get_settings


def retrieve_policy_context(
    question: str,
    k: int | None = None,
) -> list[dict]:
    """
    Retrieve relevant lending policy chunks for a question.

    Returns document content along with citation metadata.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    settings = get_settings()
    k = settings.policy_retrieval_k if k is None else k
    if k < 1:
        raise ValueError("k must be at least 1.")

    vector_store = get_policy_vector_store()

    results = vector_store.similarity_search_with_score(
        query=question.strip(),
        k=k,
    )

    retrieved_context = []

    for document, score in results:
        metadata = document.metadata

        retrieved_context.append({
            "document_name": metadata.get("document_name"),
            "page_number": metadata.get("page_number"),
            "chunk_id": metadata.get("chunk_id"),
            "content": document.page_content,
            "similarity_score": float(score),
        })

    return retrieved_context
