
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.applicant import ApplicantProfile
from backend.schemas.eligibility import EligibilityResult
from backend.schemas.statement import StatementMetrics
from backend.schemas.policy import PolicyFindings
from backend.schemas.memo import Memo
from backend.schemas.review import ReviewReport
from backend.schemas.documents import SupportingDocumentSummary


class LoanApplicationState(BaseModel):
    """Shared state for one loan application workflow."""

    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(
        min_length=2,
        description="Unique loan application case ID"
    )

    applicant_profile: ApplicantProfile | None = None

    eligibility_result: EligibilityResult | None = None

    statement_metrics: StatementMetrics | None = None

    policy_findings: PolicyFindings | None = None

    memo: Memo | None = None

    review_report: ReviewReport | None = None

    supporting_documents: list[SupportingDocumentSummary] = Field(default_factory=list)

    memo_retry_count: int = Field(
        default=0,
        ge=0,
        le=2,
        description="Number of memo revision attempts"
    )

    status: Literal[
        "received",
        "intake_validated",
        "analysis_in_progress",
        "analysis_completed",
        "memo_generated",
        "review_pending",
        "completed",
        "needs_human_review",
        "failed"
    ] = "received"
