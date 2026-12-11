
import pytest

from backend.agents.policy_agent import validate_policy_citations
from backend.schemas.policy import PolicyCitation, PolicyFindings


@pytest.fixture
def retrieved_chunks():
    return [
        {
            "document_name": "LoanLens_Synthetic_Lending_Policy.pdf",
            "page_number": 1,
            "section": "2. Applicant criteria",
            "chunk_id": "chunk-001",
            "content": (
                "POL-ELIG-001 — Minimum age: Applicant should be "
                "at least 21 years old at application."
            ),
        }
    ]


@pytest.fixture
def valid_citation():
    return PolicyCitation(
        document_name="LoanLens_Synthetic_Lending_Policy.pdf",
        page_number=1,
        section="2. Applicant criteria",
        chunk_id="chunk-001",
        excerpt=(
            "POL-ELIG-001 — Minimum age: Applicant should be "
            "at least 21 years old at application."
        ),
    )


def test_valid_citation_is_preserved(retrieved_chunks, valid_citation):
    findings = PolicyFindings(
        applicant_id="LN-1001",
        findings=["Minimum applicant age is 21 years."],
        citations=[valid_citation],
    )

    result = validate_policy_citations(findings, retrieved_chunks)

    assert len(result.citations) == 1
    assert result.citations[0].chunk_id == "chunk-001"
    assert result.requires_manual_review is False


def test_unknown_chunk_id_is_rejected_and_manual_review_required(
    retrieved_chunks, valid_citation
):
    invalid_citation = valid_citation.model_copy(
        update={"chunk_id": "unknown-chunk"}
    )

    findings = PolicyFindings(
        applicant_id="LN-1001",
        citations=[invalid_citation],
    )

    result = validate_policy_citations(findings, retrieved_chunks)

    assert result.citations == []
    assert result.requires_manual_review is True


@pytest.mark.parametrize(
    "field, incorrect_value",
    [
        ("document_name", "Incorrect_Policy.pdf"),
        ("page_number", 2),
        ("excerpt", "This text does not exist in the source."),
    ],
)
def test_incorrect_citation_details_are_rejected(
    retrieved_chunks, valid_citation, field, incorrect_value
):
    invalid_citation = valid_citation.model_copy(
        update={field: incorrect_value}
    )

    findings = PolicyFindings(
        applicant_id="LN-1001",
        citations=[invalid_citation],
    )

    result = validate_policy_citations(findings, retrieved_chunks)

    assert result.citations == []
    assert result.requires_manual_review is True


def test_no_citations_requires_manual_review(retrieved_chunks):
    findings = PolicyFindings(
        applicant_id="LN-1001",
        findings=["A policy finding without a citation."],
        citations=[],
    )

    result = validate_policy_citations(findings, retrieved_chunks)

    assert result.citations == []
    assert result.requires_manual_review is True


def test_mixed_valid_and_invalid_citations(
    retrieved_chunks, valid_citation
):
    invalid_citation = valid_citation.model_copy(
        update={"page_number": 2}
    )

    findings = PolicyFindings(
        applicant_id="LN-1001",
        citations=[valid_citation, invalid_citation],
    )

    result = validate_policy_citations(findings, retrieved_chunks)

    assert len(result.citations) == 1
    assert result.citations[0].chunk_id == "chunk-001"
    assert result.requires_manual_review is True
    assert any(
        "failed source verification" in finding
        for finding in result.findings
    )


def test_wrong_section_is_rejected_when_source_metadata_has_section(
    retrieved_chunks, valid_citation
):
    invalid_citation = valid_citation.model_copy(
        update={"section": "3. Affordability"}
    )
    findings = PolicyFindings(
        applicant_id="LN-1001",
        citations=[invalid_citation],
    )
    result = validate_policy_citations(findings, retrieved_chunks)
    assert result.citations == []
    assert result.requires_manual_review is True
