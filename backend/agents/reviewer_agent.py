"""Independent memo review with deterministic figure/citation verification."""
from __future__ import annotations

import json
from decimal import Decimal

from langchain_core.prompts import ChatPromptTemplate

from backend.schemas.memo import Memo
from backend.schemas.review import ReviewReport
from backend.schemas.state import LoanApplicationState
from backend.services.llm_service import get_chat_model
from backend.services.observability import langfuse_chain_config
from backend.config import get_settings


REVIEW_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the independent Reviewer for LoanLens.
Review the memo against the supplied validated evidence. Look for unsupported
claims, inconsistent risk characterization, missing limitations, misleading
wording, and any suggestion that a human decision has already been made.
Never approve or reject a loan. Return a structured ReviewReport. Do not mark
figures or citations verified merely because the memo says they are verified;
the application separately performs deterministic source checks.
"""),
    ("human", """Memo:
{memo}

Evidence:
{evidence}

Validation feedback from previous attempt:
{validation_feedback}

Return the review for applicant ID {applicant_id}.
"""),
])


def _expected_figures(state: LoanApplicationState, tool_call_ids: dict[str, str]) -> set[tuple]:
    applicant = state.applicant_profile
    eligibility = state.eligibility_result
    statement = state.statement_metrics
    candidates = [
        ("Monthly net income", applicant.monthly_net_income, "applicant_intake"),
        ("Requested loan amount", applicant.requested_loan_amount, "applicant_intake"),
        ("Monthly EMI", eligibility.monthly_emi, "eligibility_service"),
        ("Total monthly obligations", eligibility.total_monthly_obligations, "eligibility_service"),
        ("Obligation-to-income ratio (%)", eligibility.oti_ratio, "eligibility_service"),
        ("Average monthly bank inflow", statement.average_monthly_inflow, "statement_service"),
        ("Average observed monthly balance", statement.average_monthly_balance, "statement_service"),
        ("Bounced transaction count", statement.bounced_payment_count, "statement_service"),
    ]
    return {
        (label, Decimal(str(value)), source, tool_call_ids[source])
        for label, value, source in candidates
        if tool_call_ids.get(source)
    }


def _verify_figures(memo: Memo, state: LoanApplicationState, tool_call_ids: dict[str, str]) -> bool:
    expected = _expected_figures(state, tool_call_ids)
    actual_items = [
        (item.label, item.value, item.source_tool, item.tool_call_id)
        for item in memo.figures
    ]
    actual = set(actual_items)
    # Every expected financial figure must be present exactly once with its
    # trusted source and call ID; a subset check would let omitted figures pass.
    return bool(expected) and len(actual_items) == len(expected) and actual == expected


def _verify_citations(state: LoanApplicationState, memo: Memo) -> bool:
    policy = state.policy_findings
    # A case may require human review for missing documents or risk signals
    # while its citations are still perfectly valid. Review status and source
    # verification are separate checks.
    if policy is None or not policy.citations:
        return False

    # The memo must preserve exactly the citations already verified by Policy Agent.
    expected = [citation.model_dump() for citation in policy.citations]
    actual = [citation.model_dump() for citation in memo.citations]
    if not expected or actual != expected:
        return False
    for citation in policy.citations:
        if not citation.document_name or not citation.chunk_id or not citation.excerpt:
            return False
    # The memo's policy summary must not claim a decision was made.
    forbidden = ("approved", "rejected", "declined", "sanctioned")
    if any(word in memo.policy_summary.lower() for word in forbidden):
        return False
    return True


def review_memo(
    memo: Memo,
    state: LoanApplicationState,
    tool_call_ids: dict[str, str] | None = None,
) -> ReviewReport:
    """Review memo narrative with an LLM and enforce deterministic checks."""
    if state.applicant_profile is None or state.policy_findings is None:
        raise ValueError("Reviewer requires applicant and policy evidence.")
    if memo.applicant_id != state.applicant_profile.applicant_id:
        raise ValueError("Memo applicant ID does not match the application.")

    ids = tool_call_ids or {}
    figures_verified = _verify_figures(memo, state, ids)
    citations_verified = _verify_citations(state, memo)

    try:
        Memo.model_validate(memo.model_dump())
        structural_valid = True
    except Exception:
        structural_valid = False

    from backend.agents.memo_agent import _build_evidence

    model = get_chat_model().with_structured_output(ReviewReport, method="json_schema")
    chain = REVIEW_PROMPT | model
    settings = get_settings()
    feedback = "None"
    report = None
    last_error: Exception | None = None

    for attempt in range(settings.structured_output_retries + 1):
        try:
            report = chain.invoke({
                "memo": json.dumps(memo.model_dump(mode="json"), ensure_ascii=False, default=str),
                "evidence": json.dumps(_build_evidence(state), ensure_ascii=False, default=str),
                "applicant_id": memo.applicant_id,
                "validation_feedback": feedback,
            }, config=langfuse_chain_config(state.case_id))
            if report.applicant_id != memo.applicant_id:
                raise ValueError("Reviewer returned an incorrect applicant ID.")
            break
        except Exception as exc:
            last_error = exc
            feedback = (
                f"Attempt {attempt + 1} failed: {type(exc).__name__}. "
                "Return a schema-valid ReviewReport with the exact applicant ID."
            )

    if report is None:
        raise RuntimeError(
            "Reviewer failed structured validation after the configured retries."
        ) from last_error

    report.figures_verified = figures_verified
    report.citations_verified = citations_verified
    report.structural_validation_passed = structural_valid

    deterministic_issues = []
    if not figures_verified:
        deterministic_issues.append("One or more memo figures lack a matching trusted tool output and call ID.")
    if not citations_verified:
        deterministic_issues.append("Policy citations are missing, unverified, or require manual review.")
    if not structural_valid:
        deterministic_issues.append("Memo failed structural schema validation.")
    if memo.human_review_required is not True:
        deterministic_issues.append("Memo must explicitly require human review.")

    report.issues = list(dict.fromkeys(report.issues + deterministic_issues))
    if state.policy_findings.requires_manual_review:
        report.status = "human_review"
        report.reviewer_summary = (
            report.reviewer_summary + " Policy evidence requires human review."
        )
    elif deterministic_issues:
        report.status = "needs_revision"
        report.correction_instructions = list(dict.fromkeys(
            report.correction_instructions + deterministic_issues
        ))
    elif report.status == "passed":
        report.reviewer_summary = report.reviewer_summary
    return report
