import pytest
from pydantic import ValidationError

from backend.agents.intake_agent import validate_applicant_intake, summarize_supporting_pdf


def valid_form():
    return {
        "applicant_id": "LN-2001",
        "full_name": "Aarav Sharma",
        "age": 29,
        "employment_type": "salaried",
        "employer_name": "Example Technologies",
        "monthly_net_income": "70000",
        "existing_monthly_obligations": "10000",
        "requested_loan_amount": "400000",
        "requested_tenure_months": 36,
    }


def test_validates_applicant_form():
    applicant = validate_applicant_intake(valid_form())
    assert applicant.applicant_id == "LN-2001"


def test_rejects_invalid_applicant_form():
    data = valid_form()
    data["age"] = 16
    with pytest.raises(ValidationError):
        validate_applicant_intake(data)



def test_summarizes_supporting_pdf_without_returning_raw_text():
    from pathlib import Path

    pdf_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "policies"
        / "LoanLens_Synthetic_Lending_Policy.pdf"
    )
    result = summarize_supporting_pdf(pdf_path, "salary_slip")
    assert result.extraction_status == "text_extracted"
    assert result.page_count > 0
    assert result.extracted_text_characters > 0
    assert not hasattr(result, "extracted_text")


def test_missing_supporting_pdf_requires_manual_review(tmp_path):
    result = summarize_supporting_pdf(tmp_path / "missing.pdf", "id_document")
    assert result.extraction_status == "requires_manual_review"
    assert result.page_count == 0
