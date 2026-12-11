
import pytest

from langchain_core.documents import Document

from backend.services.policy_chunking_service import chunk_policy_pages


def test_chunks_are_created():
    pages = [
        {
            "page_number": 1,
            "text": "This is a sample lending policy. " * 50,
        }
    ]

    result = chunk_policy_pages(
        pages,
        "sample_policy.pdf",
        chunk_size=100,
        chunk_overlap=20,
    )

    assert len(result) > 1
    assert all(isinstance(chunk, Document) for chunk in result)


def test_chunk_metadata_is_preserved():
    pages = [
        {
            "page_number": 2,
            "text": "Minimum applicant age must be 21 years.",
        }
    ]

    result = chunk_policy_pages(
        pages,
        "sample_policy.pdf",
    )

    assert result[0].metadata["document_name"] == "sample_policy.pdf"
    assert result[0].metadata["page_number"] == 2
    assert result[0].metadata["chunk_id"]


def test_chunk_ids_are_stable():
    pages = [
        {
            "page_number": 1,
            "text": "Applicant age must be at least 21 years.",
        }
    ]

    first = chunk_policy_pages(pages, "policy.pdf")
    second = chunk_policy_pages(pages, "policy.pdf")

    assert first[0].metadata["chunk_id"] == second[0].metadata["chunk_id"]


def test_empty_pages_are_rejected():
    with pytest.raises(ValueError, match="No PDF pages"):
        chunk_policy_pages([], "policy.pdf")


def test_invalid_overlap_is_rejected():
    with pytest.raises(ValueError, match="Chunk overlap"):
        chunk_policy_pages(
            [{"page_number": 1, "text": "Sample policy text."}],
            "policy.pdf",
            chunk_size=100,
            chunk_overlap=100,
        )


def test_empty_page_text_is_rejected():
    with pytest.raises(ValueError, match="contains no text"):
        chunk_policy_pages(
            [{"page_number": 1, "text": " "}],
            "policy.pdf",
        )


def test_section_heading_is_preserved_in_chunk_metadata():
    pages = [{
        "page_number": 2,
        "text": "3. Affordability and EMI policy\\nOTI must be calculated.",
    }]
    result = chunk_policy_pages(pages, "policy.pdf")
    assert result[0].metadata["section"] == "3. Affordability and EMI policy"
