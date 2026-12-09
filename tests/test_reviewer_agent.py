from backend.agents.reviewer_agent import _verify_figures, _verify_citations
from backend.schemas.applicant import ApplicantProfile
from backend.schemas.eligibility import EligibilityResult
from backend.schemas.memo import Memo, MemoFigure
from backend.schemas.policy import PolicyFindings, PolicyCitation
from backend.schemas.state import LoanApplicationState
from backend.schemas.statement import StatementMetrics


def build_state():
    applicant = ApplicantProfile(
        applicant_id="LN-2001", full_name="Aarav Sharma", age=29,
        employment_type="salaried", employer_name="Example",
        monthly_net_income="70000", existing_monthly_obligations="10000",
        requested_loan_amount="400000", requested_tenure_months=36,
    )
    return LoanApplicationState(
        case_id="LN-2001",
        applicant_profile=applicant,
        eligibility_result=EligibilityResult(
            applicant_id="LN-2001", status="eligible", monthly_emi="13285.71",
            total_monthly_obligations="23285.71", oti_ratio="33.27",
        ),
        statement_metrics=StatementMetrics(
            applicant_id="LN-2001", months_analysed=1, total_transactions=3,
            average_monthly_inflow="70000", average_monthly_balance="45000",
            salary_credit_count=1, bounced_payment_count=0, salary_regular=True,
        ),
        policy_findings=PolicyFindings(
            applicant_id="LN-2001", findings=["Evidence checked"],
            citations=[{
                "document_name": "policy.pdf", "page_number": 1,
                "chunk_id": "chunk-1", "excerpt": "Minimum age is 21.",
            }],
        ),
        status="analysis_completed",
    )


def test_rejects_untraceable_memo_figures():
    state = build_state()
    memo = Memo(
        applicant_id="LN-2001", recommendation="medium_risk",
        executive_summary="The application needs a careful review.",
        eligibility_summary="Initial affordability checks completed.",
        statement_summary="Salary was credited during the analyzed period.",
        policy_summary="Policy evidence was retrieved and checked.",
        figures=[MemoFigure(
            label="Monthly EMI", value="1", source_tool="made_up",
            tool_call_id="fake-call",
        )],
    )
    assert _verify_figures(memo, state, {}) is False


def test_policy_citations_are_checked_from_policy_findings():
    state = build_state()
    memo = Memo(
        applicant_id="LN-2001", recommendation="medium_risk",
        executive_summary="The application needs a careful review.",
        eligibility_summary="Initial affordability checks completed.",
        statement_summary="Salary was credited during the analyzed period.",
        policy_summary="Policy evidence was retrieved and checked.",
        citations=[PolicyCitation(
            document_name="policy.pdf", page_number=1,
            chunk_id="chunk-1", excerpt="Minimum age is 21.",
        )],
    )
    assert _verify_citations(state, memo) is True
