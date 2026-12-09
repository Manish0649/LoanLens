from types import SimpleNamespace

from backend.schemas.applicant import ApplicantProfile
from backend.schemas.eligibility import EligibilityResult
from backend.schemas.memo import Memo
from backend.schemas.policy import PolicyFindings
from backend.schemas.review import ReviewReport
from backend.schemas.statement import StatementMetrics
from backend.services import workflow_service


def applicant():
    return ApplicantProfile(
        applicant_id="LN-3001", full_name="Test Applicant", age=30,
        employment_type="salaried", employer_name="Example",
        monthly_net_income="80000", existing_monthly_obligations="10000",
        requested_loan_amount="300000", requested_tenure_months=36,
    )


def test_workflow_retries_memo_then_completes(monkeypatch, tmp_path):
    csv_path = tmp_path / "statement.csv"
    csv_path.write_text("placeholder", encoding="utf-8")

    monkeypatch.setattr(
        workflow_service, "evaluate_eligibility",
        lambda *_: EligibilityResult(
            applicant_id="LN-3001", status="eligible", monthly_emi="10000",
            total_monthly_obligations="20000", oti_ratio="25",
        ),
    )
    monkeypatch.setattr(
        workflow_service, "analyze_bank_statement",
        lambda *_: StatementMetrics(
            applicant_id="LN-3001", months_analysed=1, total_transactions=2,
            average_monthly_inflow="80000", average_monthly_balance="50000",
            salary_credit_count=1, bounced_payment_count=0, salary_regular=True,
        ),
    )
    monkeypatch.setattr(
        workflow_service, "analyse_policy",
        lambda *_: PolicyFindings(
            applicant_id="LN-3001", findings=["Policy evidence checked"],
            citations=[{
                "document_name": "policy.pdf", "page_number": 1,
                "chunk_id": "chunk-1", "excerpt": "Policy excerpt.",
            }],
        ),
    )
    monkeypatch.setattr(
        workflow_service, "get_settings",
        lambda: SimpleNamespace(memo_max_retries=1),
    )

    memo_calls = []
    def fake_generate(state, **kwargs):
        memo_calls.append(kwargs)
        return Memo(
            applicant_id="LN-3001", recommendation="medium_risk",
            executive_summary="The applicant requires standard review.",
            eligibility_summary="Initial affordability checks completed.",
            statement_summary="The bank statement was analyzed.",
            policy_summary="Policy evidence was reviewed.",
            human_review_required=True,
        )
    monkeypatch.setattr(workflow_service, "generate_memo", fake_generate)

    review_calls = []
    def fake_review(memo, state, **kwargs):
        review_calls.append(memo)
        if len(review_calls) == 1:
            return ReviewReport(
                applicant_id="LN-3001", status="needs_revision",
                figures_verified=True, citations_verified=True,
                structural_validation_passed=True,
                correction_instructions=["Clarify the summary."],
                reviewer_summary="One revision is required.",
            )
        return ReviewReport(
            applicant_id="LN-3001", status="passed",
            figures_verified=True, citations_verified=True,
            structural_validation_passed=True,
            reviewer_summary="Review passed.",
        )
    monkeypatch.setattr(workflow_service, "review_memo", fake_review)

    result = workflow_service.run_application_workflow(
        applicant=applicant(),
        statement_csv_path=str(csv_path),
        rule_code="DEMO_RULE",
    )

    assert result.status == "completed"
    assert result.memo_retry_count == 1
    assert len(memo_calls) == 2
    assert result.memo.human_review_required is True
    assert memo_calls[1]["correction_instructions"] == ["Clarify the summary."]


def test_workflow_rejects_missing_rule_code():
    import pytest
    with pytest.raises(ValueError, match="rule code"):
        workflow_service.run_application_workflow(
            applicant=applicant(),
            statement_csv_path="statement.csv",
            rule_code=" ",
        )
