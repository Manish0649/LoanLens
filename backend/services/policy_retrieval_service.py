"""Multi-query retrieval for relevant lending-policy evidence."""
from __future__ import annotations

from backend.services.vector_store_service import get_policy_vector_store
from backend.config import get_settings


POLICY_ASPECT_QUERIES = (
    "applicant eligibility minimum and maximum age, employment type, "
    "income verification, loan EMI calculation, annual interest rate, "
    "principal, repayment tenure, obligation-to-income ratio and affordability threshold",
    "bank statement review period, monthly inflow, salary credit regularity, "
    "income stability, bounced cheque, bounced EMI, returned payment and transaction data quality",
    "missing identity document, missing salary slip, incomplete or conflicting evidence, "
    "manual review, human final lending decision, policy citations and audit traceability",
)


def build_policy_search_queries(question: str) -> list[str]:
    """Combine the user-specific question with the policy areas needed for screening."""
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    queries = [question.strip(), *POLICY_ASPECT_QUERIES]
    # Keep insertion order while removing duplicate strings.
    return list(dict.fromkeys(query for query in queries if query))


def retrieve_policy_context(
    question: str,
    k: int | None = None,
) -> list[dict]:
    """
    Retrieve policy evidence using the specific question plus focused policy queries.

    Results are deduplicated by stable chunk_id. `vector_distance` is the raw
    score returned by the vector store; it is not a percentage or confidence.
    Lower distance is generally a closer match for the configured COSINE metric.
    """
    settings = get_settings()
    per_query_k = settings.policy_retrieval_k if k is None else k
    if per_query_k < 1:
        raise ValueError("k must be at least 1.")

    vector_store = get_policy_vector_store()
    best_by_chunk: dict[str, dict] = {}

    for search_query in build_policy_search_queries(question):
        results = vector_store.similarity_search_with_score(
            query=search_query,
            k=per_query_k,
        )

        for document, score in results:
            metadata = document.metadata
            chunk_id = metadata.get("chunk_id")
            if not chunk_id:
                continue

            candidate = {
                "document_name": metadata.get("document_name"),
                "page_number": metadata.get("page_number"),
                "section": metadata.get("section"),
                "chunk_id": chunk_id,
                "content": document.page_content,
                "vector_distance": float(score),
                "matched_query": search_query,
            }

            current = best_by_chunk.get(chunk_id)
            if current is None or candidate["vector_distance"] < current["vector_distance"]:
                best_by_chunk[chunk_id] = candidate

    return sorted(
        best_by_chunk.values(),
        key=lambda item: item["vector_distance"],
    )
