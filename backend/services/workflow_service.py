"""Deterministic application workflow called by the CrewAI supervisor."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from backend.config import get_settings
from backend.schemas.applicant import ApplicantProfile
from backend.schemas.state import LoanApplicationState
from backend.services.eligibility_service import evaluate_eligibility
from backend.services.statement_service import analyze_bank_statement
from backend.agents.policy_agent import analyse_policy
from backend.agents.memo_agent import generate_memo
from backend.agents.reviewer_agent import review_memo
from backend.utils.pii import mask_applicant_pii


def run_application_workflow(
    applicant: ApplicantProfile,
    statement_csv_path: str,
    rule_code: str,
    policy_question: str | None = None,
) -> LoanApplicationState:
    """Run independent analysis tasks concurrently, then memo and review."""
    if not statement_csv_path:
        raise ValueError("A bank statement CSV path is required.")
    if not rule_code or not rule_code.strip():
        raise ValueError("A lending rule code is required.")

    applicant_id = applicant.applicant_id
    question = policy_question or (
        "Review the applicable personal-loan age, affordability, income, "
        "salary regularity, bounced-payment and manual-review requirements."
    )
    question = mask_applicant_pii(
        question,
        applicant.full_name,
        applicant.employer_name,
    )

    # Each source operation receives an opaque call ID for figure provenance.
    tool_call_ids = {
        "applicant_intake": f"intake-{uuid4().hex}",
        "eligibility_service": f"eligibility-{uuid4().hex}",
        "statement_service": f"statement-{uuid4().hex}",
        "policy_agent": f"policy-{uuid4().hex}",
    }

    settings = get_settings()

    # These analyses are independent after applicant validation.
    with ThreadPoolExecutor(max_workers=settings.workflow_max_parallel_tasks) as executor:
        eligibility_future = executor.submit(evaluate_eligibility, applicant, rule_code)
        statement_future = executor.submit(
            analyze_bank_statement, statement_csv_path, applicant_id
        )
        policy_future = executor.submit(analyse_policy, applicant_id, question)

        eligibility = eligibility_future.result()
        statement = statement_future.result()
        policy = policy_future.result()

    state = LoanApplicationState(
        case_id=f"CASE-{uuid4().hex[:12].upper()}",
        applicant_profile=applicant,
        eligibility_result=eligibility,
        statement_metrics=statement,
        policy_findings=policy,
        status="analysis_completed",
    )

    correction_instructions: list[str] = []

    for attempt in range(settings.memo_max_retries + 1):
        state.memo = generate_memo(
            state,
            tool_call_ids=tool_call_ids,
            correction_instructions=correction_instructions,
        )
        state.status = "review_pending"

        state.review_report = review_memo(
            state.memo,
            state,
            tool_call_ids=tool_call_ids,
        )

        if state.review_report.status == "passed":
            state.status = "completed"
            break

        if state.review_report.status == "human_review":
            state.status = "needs_human_review"
            break

        if attempt >= settings.memo_max_retries:
            state.status = "needs_human_review"
            break

        state.memo_retry_count += 1
        correction_instructions = state.review_report.correction_instructions or state.review_report.issues

    # The memo is always a pre-screening aid; a human must make the decision.
    if state.memo is not None:
        state.memo.human_review_required = True

    return state
