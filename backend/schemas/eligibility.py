
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EligibilityResult(BaseModel):
    """Structured output from the Eligibility Agent."""

    model_config = ConfigDict(extra="forbid")

    applicant_id: str = Field(
        min_length=2,
        description="Application reference ID"
    )

    status: Literal[
        "eligible",
        "ineligible",
        "manual_review"
    ]

    monthly_emi: Decimal = Field(
        ge=0,
        description="Estimated EMI for the requested loan"
    )

    total_monthly_obligations: Decimal = Field(
        ge=0,
        description="Existing obligations plus proposed EMI"
    )

    oti_ratio: Decimal = Field(
        ge=0,
        description="Obligation-to-income ratio as a percentage"
    )

    reasons: list[str] = Field(
        default_factory=list,
        description="Reasons supporting the screening result"
    )

    rule_references: list[str] = Field(
        default_factory=list,
        description="References to the lending rules used"
    )
