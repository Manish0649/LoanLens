from decimal import Decimal

from backend.agents.memo_agent import _trusted_figures
from backend.schemas.applicant import ApplicantProfile
from backend.schemas.eligibility import EligibilityResult
from backend.schemas.policy import PolicyFindings
from backend.schemas.state import LoanApplicationState
from backend.schemas.statement import StatementMetrics


def build_state():
    applicant = ApplicantProfile(
        applicant_id="LN-2001", full_name="Aarav Sharma", age=29,
        employment_type="salaried", employer_name="Example",
        monthly_net_income="70000", existing_monthly_obligations="10000",
        requested_loan_amount="400000", requested_tenure_months=36,
    )
    eligibility = EligibilityResult(
        applicant_id="LN-2001", status="eligible", monthly_emi="13285.71",
        total_monthly_obligations="23285.71", oti_ratio="33.27",
    )
    statement = StatementMetrics(
        applicant_id="LN-2001", months_analysed=1, total_transactions=3,
        average_monthly_inflow="70000", average_monthly_balance="45000",
        salary_credit_count=1, bounced_payment_count=0, salary_regular=True,
    )
    policy = PolicyFindings(
        applicant_id="LN-2001", findings=["Evidence checked"],
        citations=[{
            "document_name": "policy.pdf", "page_number": 1,
            "chunk_id": "chunk-1", "excerpt": "Minimum age is 21.",
        }],
    )
    return LoanApplicationState(
        case_id="LN-2001", applicant_profile=applicant,
        eligibility_result=eligibility, statement_metrics=statement,
        policy_findings=policy, status="analysis_completed",
    )


def test_trusted_figures_use_tool_call_ids():
    state = build_state()
    ids = {
        "applicant_intake": "intake-1",
        "eligibility_service": "eligibility-1",
        "statement_service": "statement-1",
    }
    figures = _trusted_figures(state, ids)
    assert len(figures) == 8
    assert all(item.tool_call_id for item in figures)
    emi = next(item for item in figures if item.label == "Monthly EMI")
    assert emi.value == Decimal("13285.71")
    assert emi.source_tool == "eligibility_service"


def test_missing_tool_call_id_omits_figure():
    state = build_state()
    figures = _trusted_figures(state, {})
    assert figures == []
