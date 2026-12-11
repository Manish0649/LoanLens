from langchain_core.documents import Document

from backend.services import policy_retrieval_service as retrieval


class FakeVectorStore:
    def __init__(self):
        self.queries = []

    def similarity_search_with_score(self, query, k):
        self.queries.append((query, k))
        if "minimum and maximum applicant age" in query:
            return [
                (
                    Document(
                        page_content="Applicant must be between 21 and 60.",
                        metadata={
                            "document_name": "policy.pdf",
                            "page_number": 1,
                            "chunk_id": "age-chunk",
                        },
                    ),
                    0.12,
                )
            ]
        if "bounced cheque" in query:
            return [
                (
                    Document(
                        page_content="Bounced payments require human review.",
                        metadata={
                            "document_name": "policy.pdf",
                            "page_number": 3,
                            "chunk_id": "bounce-chunk",
                        },
                    ),
                    0.08,
                ),
                (
                    Document(
                        page_content="Applicant must be between 21 and 60.",
                        metadata={
                            "document_name": "policy.pdf",
                            "page_number": 1,
                            "chunk_id": "age-chunk",
                        },
                    ),
                    0.10,
                ),
            ]
        return []


def test_policy_retrieval_searches_multiple_policy_aspects_and_deduplicates(monkeypatch):
    fake = FakeVectorStore()
    monkeypatch.setattr(retrieval, "get_policy_vector_store", lambda: fake)

    results = retrieval.retrieve_policy_context(
        "Assess this applicant's age and bounced transactions.",
        k=2,
    )

    assert len(fake.queries) > 2
    assert len(results) == 2
    assert {item["chunk_id"] for item in results} == {
        "age-chunk",
        "bounce-chunk",
    }
    assert results[0]["vector_distance"] == 0.08
    assert "similarity_score" not in results[0]


def test_policy_search_queries_reject_empty_question():
    import pytest

    with pytest.raises(ValueError):
        retrieval.build_policy_search_queries("   ")
