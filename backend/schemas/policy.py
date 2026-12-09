
from pydantic import BaseModel, ConfigDict, Field


class PolicyCitation(BaseModel):
    """Reference to a retrieved lending policy document."""

    model_config = ConfigDict(extra="forbid")

    document_name: str = Field(min_length=1)

    page_number: int = Field(ge=1)

    section: str | None = None

    chunk_id: str = Field(
        min_length=1,
        description="Unique ID of the retrieved policy chunk"
    )

    excerpt: str = Field(
        min_length=1,
        description="Relevant text from the policy document"
    )


class PolicyFindings(BaseModel):
    """Structured output from the Policy Agent."""

    model_config = ConfigDict(extra="forbid")

    applicant_id: str = Field(min_length=2)

    relevant_policies: list[str] = Field(
        default_factory=list,
        description="Relevant lending policy requirements"
    )

    findings: list[str] = Field(
        default_factory=list,
        description="How the applicant's profile relates to the policies"
    )

    citations: list[PolicyCitation] = Field(
        default_factory=list,
        description="Sources supporting the policy findings"
    )

    requires_manual_review: bool = Field(
        default=False,
        description="Whether policy interpretation requires human review"
    )
