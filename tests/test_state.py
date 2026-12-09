
from backend.schemas.state import LoanApplicationState


def test_initial_state():
    state = LoanApplicationState(case_id="CASE001")

    assert state.case_id == "CASE001"
    assert state.status == "received"
    assert state.memo_retry_count == 0
    assert state.applicant_profile is None
    assert state.eligibility_result is None
    assert state.statement_metrics is None
    assert state.policy_findings is None
    assert state.memo is None
    assert state.review_report is None
    assert state.supporting_documents == []


def test_state_with_updated_status():
    state = LoanApplicationState(
        case_id="CASE002",
        status="analysis_in_progress"
    )

    assert state.status == "analysis_in_progress"


def test_retry_count_limit():
    state = LoanApplicationState(
        case_id="CASE003",
        memo_retry_count=2
    )

    assert state.memo_retry_count == 2
