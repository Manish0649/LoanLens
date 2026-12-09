
"""CrewAI supervisor entry point for LoanLens."""
from __future__ import annotations

import logging
import threading
import uuid

from crewai import Agent, Crew, LLM, Process, Task
from crewai.tools import tool

from backend.config import get_settings
from backend.schemas.applicant import ApplicantProfile
from backend.schemas.state import LoanApplicationState
from backend.services.workflow_service import run_application_workflow


logger = logging.getLogger(__name__)

# Stores validated workflow results until the corresponding CrewAI
# execution has completed. The lock protects concurrent API requests.
_WORKFLOW_RESULTS: dict[str, LoanApplicationState] = {}
_WORKFLOW_RESULTS_LOCK = threading.Lock()


@tool("Run validated LoanLens pre-screening workflow")
def run_loanlens_workflow(
    applicant_json: str,
    statement_csv_path: str,
    rule_code: str,
    workflow_run_id: str,
    policy_question: str = "",
) -> str:
    """Execute the validated LoanLens pre-screening workflow.

    Args:
        applicant_json: JSON matching the ApplicantProfile schema.
        statement_csv_path: Server-side path to the uploaded bank CSV.
        rule_code: Active lending rule code in PostgreSQL.
        workflow_run_id: Unique ID for this workflow execution.
        policy_question: Optional question for policy retrieval.
    """
    try:
        logger.info("Workflow tool started")

        applicant = ApplicantProfile.model_validate_json(applicant_json)

        result = run_application_workflow(
            applicant=applicant,
            statement_csv_path=statement_csv_path,
            rule_code=rule_code,
            policy_question=policy_question or None,
        )

        # Validate the complete result before storing it.
        validated_state = LoanApplicationState.model_validate(
            result.model_dump()
        )

        if (
            validated_state.applicant_profile is None
            or validated_state.applicant_profile.applicant_id
            != applicant.applicant_id
            or validated_state.memo is None
            or validated_state.review_report is None
            or validated_state.memo.human_review_required is not True
        ):
            raise ValueError(
                "Workflow returned an incomplete or invalid application state."
            )

        if validated_state.memo.applicant_id != applicant.applicant_id:
            raise ValueError("Memo applicant ID does not match.")

        with _WORKFLOW_RESULTS_LOCK:
            _WORKFLOW_RESULTS[workflow_run_id] = validated_state

        logger.info(
            "Workflow tool completed successfully for applicant %s",
            applicant.applicant_id,
        )

        # Return only a simple marker. Do not send the complete state
        # through Gemini, where it could be reformatted or corrupted.
        return f"WORKFLOW_COMPLETED:{workflow_run_id}"

    except Exception:
        logger.exception("Original exception inside run_loanlens_workflow")
        raise


def build_supervisor_crew() -> Crew:
    """Build the CrewAI supervisor using the configured Gemini model."""
    settings = get_settings()

    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing from the .env file.")

    llm = LLM(
        model=f"gemini/{settings.gemini_chat_model}",
        api_key=settings.google_api_key,
        timeout=settings.llm_timeout_seconds,
        max_tokens=settings.crewai_max_tokens,
    )

    supervisor = Agent(
        role="LoanLens Workflow Supervisor",
        goal=(
            "Coordinate the LoanLens pre-screening workflow by invoking "
            "the provided validated workflow tool exactly once."
        ),
        backstory=(
            "You are a workflow supervisor, not a lending decision-maker. "
            "The provided tool performs the complete analysis, memo generation, "
            "and independent review. You must call that tool exactly once. "
            "Never repeat the call, calculate results yourself, or make "
            "an approval or rejection decision."
        ),
        llm=llm,
        tools=[run_loanlens_workflow],
        allow_delegation=False,
        max_iter=1,
        verbose=settings.debug,
    )

    task = Task(
        description=(
            "Call the Run validated LoanLens pre-screening workflow tool "
            "exactly once using these arguments:\n"
            "applicant_json={applicant_json}\n"
            "statement_csv_path={statement_csv_path}\n"
            "rule_code={rule_code}\n"
            "workflow_run_id={workflow_run_id}\n"
            "policy_question={policy_question}\n\n"
            "After the tool returns, return its completion marker unchanged. "
            "Do not call the tool again. Do not generate, reconstruct, "
            "summarize, or modify application data."
        ),
        expected_output=(
            "The exact workflow completion marker returned by the tool."
        ),
        agent=supervisor,
    )

    return Crew(
        agents=[supervisor],
        tasks=[task],
        process=Process.sequential,
        verbose=settings.debug,
        memory=False,
    )


def kickoff_supervisor(
    applicant: ApplicantProfile,
    statement_csv_path: str,
    rule_code: str | None = None,
    policy_question: str = "",
) -> LoanApplicationState:
    """Execute CrewAI and retrieve the original validated workflow state."""

    settings = get_settings()
    workflow_run_id = uuid.uuid4().hex

    inputs = {
        "applicant_json": applicant.model_dump_json(),
        "statement_csv_path": statement_csv_path,
        "rule_code": rule_code or settings.default_rule_code,
        "workflow_run_id": workflow_run_id,
        "policy_question": policy_question,
    }

    try:
        logger.info(
            "Starting CrewAI supervisor for applicant %s",
            applicant.applicant_id,
        )

        # CrewAI invokes the workflow tool. Its generated final text
        # is deliberately not used as the application result.
        build_supervisor_crew().kickoff(inputs=inputs)

        with _WORKFLOW_RESULTS_LOCK:
            state = _WORKFLOW_RESULTS.pop(workflow_run_id, None)

        if state is None:
            raise RuntimeError(
                "CrewAI did not complete the validated workflow tool."
            )

        # Final integrity checks before returning to the API.
        if (
            state.applicant_profile is None
            or state.applicant_profile.applicant_id != applicant.applicant_id
            or state.memo is None
            or state.review_report is None
        ):
            raise ValueError(
                "Workflow returned an incomplete or mismatched application."
            )

        if state.memo.applicant_id != applicant.applicant_id:
            raise ValueError("Memo applicant ID does not match.")

        if state.memo.human_review_required is not True:
            raise ValueError("Mandatory human review was not preserved.")

        logger.info(
            "CrewAI supervisor completed for applicant %s with status %s",
            applicant.applicant_id,
            state.status,
        )

        return state

    except Exception:
        with _WORKFLOW_RESULTS_LOCK:
            _WORKFLOW_RESULTS.pop(workflow_run_id, None)

        logger.exception("CrewAI supervisor workflow failed.")
        raise
