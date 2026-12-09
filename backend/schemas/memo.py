
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.policy import PolicyCitation


class MemoFigure(BaseModel):
    """A financial figure with its source information."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1)

    value: Decimal

    source_tool: str = Field(
        min_length=1,
        description="Tool that generated this figure"
    )

    tool_call_id: str = Field(
        min_length=1,
        description="Trace ID of the tool execution"
    )


class Memo(BaseModel):
    """Structured personal loan pre-screening recommendation memo."""

    model_config = ConfigDict(extra="forbid")

    applicant_id: str = Field(min_length=2)

    recommendation: Literal[
        "low_risk",
        "medium_risk",
        "high_risk",
        "insufficient_information"
    ]

    executive_summary: str = Field(min_length=10)

    eligibility_summary: str = Field(min_length=1)

    statement_summary: str = Field(min_length=1)

    policy_summary: str = Field(min_length=1)

    key_findings: list[str] = Field(
        default_factory=list
    )

    figures: list[MemoFigure] = Field(
        default_factory=list,
        description="Important figures with traceable sources"
    )

    citations: list[PolicyCitation] = Field(
        default_factory=list,
        description="Policy citations copied from the verified Policy Agent output"
    )

    limitations: list[str] = Field(
        default_factory=list,
        description="Missing information or limitations"
    )

    human_review_required: bool = True
