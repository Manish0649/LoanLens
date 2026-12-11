"""Document Intake: applicant form validation and supporting-document intake."""
from pathlib import Path

from backend.schemas.applicant import ApplicantProfile
from backend.schemas.documents import SupportingDocumentSummary
from backend.services.pdf_service import extract_pdf_pages


def validate_applicant_intake(form_data: dict) -> ApplicantProfile:
    """Validate applicant form JSON before downstream analysis."""
    return ApplicantProfile.model_validate(form_data)


def summarize_supporting_pdf(
    file_path: str | Path,
    document_type: str,
) -> SupportingDocumentSummary:
    """Extract PDF text locally and return metadata only, not raw PII-bearing text."""
    path = Path(file_path)
    if document_type not in {"id_document", "salary_slip"}:
        raise ValueError("Unsupported supporting document type.")
    try:
        pages = extract_pdf_pages(path)
        character_count = sum(len(page["text"]) for page in pages)
        return SupportingDocumentSummary(
            document_type=document_type,
            document_name=path.name,
            page_count=len(pages),
            extracted_text_characters=character_count,
            extraction_status="text_extracted",
            notes=[
                "Text was extracted locally; raw document text is not sent to the LLM.",
                "Extracted fields have not been automatically reconciled with the applicant form; human verification is required.",
            ],
        )
    except Exception as exc:
        return SupportingDocumentSummary(
            document_type=document_type,
            document_name=path.name,
            page_count=0,
            extracted_text_characters=0,
            extraction_status="requires_manual_review",
            notes=[f"Document text extraction needs manual review: {type(exc).__name__}."],
        )
