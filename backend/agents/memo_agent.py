"""Memo generation from validated LoanLens evidence.

Only PII-minimized inputs are sent to the LLM. Financial figures in the final
memo are rebuilt from trusted service outputs, never copied from model output.
"""
from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from langchain_core.prompts import ChatPromptTemplate

from backend.schemas.memo import Memo, MemoFigure
from backend.schemas.state import LoanApplicationState
from backend.services.llm_service import get_chat_model
from backend.services.observability import langfuse_chain_config
from backend.config import get_settings


MEMO_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the Memo Writer Agent for LoanLens, a personal-loan
pre-screening assistant used by bank relationship managers.

Produce a balanced, evidence-based pre-screening memo using only the supplied
validated evidence. Do not invent values, policy thresholds, missing documents,
or facts. Clearly distinguish measured facts from interpretation. If evidence
is missing, conflicting, or limited, state the limitation and use
'insufficient_information' where appropriate. Never say that a loan is
approved, sanctioned, rejected, or declined. The recommendation is a risk
assessment for a human reviewer, not a lending decision. Always set
human_review_required to true. Do not add financial figures to the figures
field; the application will attach source-verified figures after generation.
"""),
    ("human", """Validated application evidence (PII-minimized):
{evidence}

Reviewer correction instructions, if any:
{correction_instructions}

Return a structured Memo for applicant ID {applicant_id}.
"""),
])


def _jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, Decimal):
        return str(value)
    return value


def _build_evidence(state: LoanApplicationState) -> dict:
    applicant = state.applicant_profile
    eligibility = state.eligibility_result
    statement = state.statement_metrics
    policy = state.policy_findings

    return {
        "applicant": {
            "applicant_id": applicant.applicant_id,
            "age": applicant.age,
            "employment_type": applicant.employment_type,
            "monthly_net_income": str(applicant.monthly_net_income),
            "existing_monthly_obligations": str(applicant.existing_monthly_obligations),
            "requested_loan_amount": str(applicant.requested_loan_amount),
            "requested_tenure_months": applicant.requested_tenure_months,
            # full_name and employer_name are intentionally excluded from prompts
        },
        "eligibility": _jsonable(eligibility),
        "bank_statement": _jsonable(statement),
        "policy": _jsonable(policy),
    }


def _trusted_figures(
    state: LoanApplicationState,
    tool_call_ids: dict[str, str],
) -> list[MemoFigure]:
    figures: list[MemoFigure] = []

    def add(label: str, value: Decimal | int, source: str) -> None:
        call_id = tool_call_ids.get(source)
        if not call_id:
            return
        figures.append(MemoFigure(
            label=label,
            value=Decimal(str(value)),
            source_tool=source,
            tool_call_id=call_id,
        ))

    eligibility = state.eligibility_result
    statement = state.statement_metrics
    applicant = state.applicant_profile

    add("Monthly net income", applicant.monthly_net_income, "applicant_intake")
    add("Requested loan amount", applicant.requested_loan_amount, "applicant_intake")
    add("Monthly EMI", eligibility.monthly_emi, "eligibility_service")
    add("Total monthly obligations", eligibility.total_monthly_obligations, "eligibility_service")
    add("Obligation-to-income ratio (%)", eligibility.oti_ratio, "eligibility_service")
    add("Average monthly bank inflow", statement.average_monthly_inflow, "statement_service")
    add("Average observed monthly balance", statement.average_monthly_balance, "statement_service")
    add("Bounced transaction count", statement.bounced_payment_count, "statement_service")
    return figures


def generate_memo(
    state: LoanApplicationState,
    tool_call_ids: dict[str, str] | None = None,
    correction_instructions: list[str] | None = None,
) -> Memo:
    """Generate a structured memo from completed, validated analysis outputs."""
    required = {
        "applicant_profile": state.applicant_profile,
        "eligibility_result": state.eligibility_result,
        "statement_metrics": state.statement_metrics,
        "policy_findings": state.policy_findings,
    }
    missing = [name for name, value in required.items() if value is None]
    if missing:
        raise ValueError(f"Cannot generate memo; missing validated inputs: {', '.join(missing)}")

    evidence = _build_evidence(state)
    model = get_chat_model().with_structured_output(Memo, method="json_schema")
    chain = MEMO_PROMPT | model
    trusted_ids = tool_call_ids or {}
    feedback = list(correction_instructions or [])
    settings = get_settings()
    last_error: Exception | None = None

    for attempt in range(settings.structured_output_retries + 1):
        try:
            memo = chain.invoke({
                "evidence": json.dumps(evidence, ensure_ascii=False, default=str),
                "correction_instructions": "\\n".join(feedback) or "None",
                "applicant_id": state.applicant_profile.applicant_id,
            }, config=langfuse_chain_config(state.case_id))

            if memo.applicant_id != state.applicant_profile.applicant_id:
                raise ValueError("Memo Writer returned an incorrect applicant ID.")

            # Replace all model-generated figures/citations with trusted evidence.
            memo.figures = _trusted_figures(state, trusted_ids)
            memo.citations = list(state.policy_findings.citations)
            if (
                state.eligibility_result.status != "eligible"
                or state.policy_findings.requires_manual_review
            ):
                memo.recommendation = "insufficient_information"
                memo.limitations.append(
                    "Automated checks require additional human assessment before any lending decision."
                )
            if len(memo.figures) < 8:
                memo.limitations.append(
                    "Some financial figures were omitted because source tool-call IDs were unavailable."
                )
            memo.human_review_required = True
            return memo
        except Exception as exc:
            last_error = exc
            feedback.append(
                f"Attempt {attempt + 1} failed validation: {type(exc).__name__}. "
                "Return a schema-valid Memo with the exact applicant ID."
            )

    raise RuntimeError(
        "Memo generation failed structured validation after the configured retries."
    ) from last_error
