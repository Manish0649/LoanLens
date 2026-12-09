
import pytest
from pydantic import ValidationError

from backend.schemas.policy import PolicyFindings
from backend.schemas.memo import Memo, MemoFigure
from backend.schemas.review import ReviewReport


def test_valid_policy_findings():
    result = PolicyFindings(
        applicant_id="LN-1001",
        relevant_policies=["Minimum income requirement"],
        findings=["Applicant meets the minimum income requirement"],
        citations=[
            {
                "document_name": "Personal_Loan_Policy.pdf",
                "page_number": 5,
                "section": "Income Criteria",
                "chunk_id": "chunk-001",
                "excerpt": "Minimum monthly income must be Rs. 25,000."
            }
        ],
        requires_manual_review=False,
    )

    assert result.applicant_id == "LN-1001"
    assert result.citations[0].page_number == 5


def test_invalid_policy_page_number():
    with pytest.raises(ValidationError):
        PolicyFindings(
            applicant_id="LN-1001",
            citations=[
                {
                    "document_name": "policy.pdf",
                    "page_number": 0,
                    "chunk_id": "chunk-001",
                    "excerpt": "Policy text"
                }
            ]
        )


def test_valid_memo_figure():
    figure = MemoFigure(
        label="Monthly EMI",
        value="12200.50",
        source_tool="emi_calculator",
        tool_call_id="call-001",
    )

    assert figure.value == 12200.50


def test_valid_memo():
    memo = Memo(
        applicant_id="LN-1001",
        recommendation="medium_risk",
        executive_summary="The applicant meets some initial screening criteria.",
        eligibility_summary="Initial eligibility checks completed.",
        statement_summary="Salary credits appear regular.",
        policy_summary="Relevant policy requirements were reviewed.",
        key_findings=["One bounced payment detected"],
        figures=[
            {
                "label": "Monthly EMI",
                "value": "12200.50",
                "source_tool": "emi_calculator",
                "tool_call_id": "call-001",
            }
        ],
        limitations=["Credit report not available"],
        human_review_required=True,
    )

    assert memo.human_review_required is True
    assert len(memo.figures) == 1


def test_invalid_memo_recommendation():
    with pytest.raises(ValidationError):
        Memo(
            applicant_id="LN-1001",
            recommendation="approved",
            executive_summary="Test summary for applicant.",
            eligibility_summary="Eligible",
            statement_summary="Regular salary",
            policy_summary="Policy checked",
        )


def test_valid_review_report():
    report = ReviewReport(
        applicant_id="LN-1001",
        status="passed",
        figures_verified=True,
        citations_verified=True,
        structural_validation_passed=True,
        issues=[],
        correction_instructions=[],
        reviewer_summary="All checks passed successfully.",
    )

    assert report.status == "passed"


def test_invalid_review_status():
    with pytest.raises(ValidationError):
        ReviewReport(
            applicant_id="LN-1001",
            status="approved",
            figures_verified=True,
            citations_verified=True,
            structural_validation_passed=True,
            reviewer_summary="Review completed.",
        )
