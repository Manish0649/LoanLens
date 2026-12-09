from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SupportingDocumentSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: Literal["id_document", "salary_slip"]
    document_name: str = Field(min_length=1)
    page_count: int = Field(ge=0)
    extracted_text_characters: int = Field(ge=0)
    extraction_status: Literal["text_extracted", "requires_manual_review"]
    notes: list[str] = Field(default_factory=list)
