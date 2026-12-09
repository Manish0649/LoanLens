
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReviewReport(BaseModel):
    """Structured output from the Memo Reviewer."""

    model_config = ConfigDict(extra="forbid")

    applicant_id: str = Field(min_length=2)

    status: Literal[
        "passed",
        "needs_revision",
        "human_review"
    ]

    figures_verified: bool

    citations_verified: bool

    structural_validation_passed: bool

    issues: list[str] = Field(
        default_factory=list,
        description="Problems identified during review"
    )

    correction_instructions: list[str] = Field(
        default_factory=list,
        description="Changes required before the memo can pass review"
    )

    reviewer_summary: str = Field(
        min_length=1,
        description="Overall summary of the review"
    )
