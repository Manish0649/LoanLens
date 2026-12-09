
"""FastAPI application for LoanLens."""
from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.api.schemas import CaseQuestion, ConversationAnswer
from backend.config import get_settings
from backend.database.init_db import initialize_database
from backend.services.case_service import (
    load_case,
    record_workflow_run,
    save_case,
)
from backend.services.conversation_service import answer_case_question
from backend.agents.intake_agent import (
    validate_applicant_intake,
    summarize_supporting_pdf,
)
from backend.orchestration.crewai_supervisor import kickoff_supervisor


# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Human-in-the-loop personal loan pre-screening assistant.",
)

origins = [
    item.strip()
    for item in settings.cors_origins.split(",")
    if item.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.on_event("startup")
def startup() -> None:
    logger.info("Starting LoanLens API")
    initialize_database()
    logger.info("Database initialized successfully")


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "application": settings.app_name,
    }


@app.post("/applications/pre-screen")
def pre_screen_application(
    applicant_json: str = Form(...),
    bank_statement: UploadFile = File(...),
    id_document: UploadFile | None = File(default=None),
    salary_slip: UploadFile | None = File(default=None),
    rule_code: str = Form(default=""),
    policy_question: str = Form(default=""),
) -> dict:
    """Validate applicant JSON, extract supporting PDFs locally, and run CrewAI."""

    try:
        applicant_data = json.loads(applicant_json)
        applicant = validate_applicant_intake(applicant_data)

    except Exception as exc:
        logger.exception("Applicant intake validation failed")
        raise HTTPException(
            status_code=422,
            detail="Applicant form failed schema validation.",
        ) from exc

    upload_dir = Path(settings.upload_directory)
    upload_dir.mkdir(parents=True, exist_ok=True)

    temporary_paths: list[Path] = []

    def store_upload(
        upload: UploadFile,
        expected_suffix: str,
    ) -> Path:
        filename = Path(upload.filename or "").name

        if Path(filename).suffix.lower() != expected_suffix:
            raise HTTPException(
                status_code=415,
                detail=(
                    f"Uploaded {expected_suffix.upper()} "
                    "document has an invalid file type."
                ),
            )

        content = upload.file.read(
            settings.max_upload_mb * 1024 * 1024 + 1
        )

        if len(content) > settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Uploaded file exceeds the configured size limit.",
            )

        target = upload_dir / f"{uuid.uuid4().hex}{expected_suffix}"
        target.write_bytes(content)

        temporary_paths.append(target)

        return target

    try:
        logger.info(
            "Starting pre-screening for applicant ID: %s",
            applicant.applicant_id,
        )

        # 1. Store bank statement
        csv_path = store_upload(bank_statement, ".csv")

        # 2. Extract supporting PDF documents
        document_summaries = []

        for upload, document_type in (
            (id_document, "id_document"),
            (salary_slip, "salary_slip"),
        ):
            if upload is not None:
                pdf_path = store_upload(upload, ".pdf")

                summary = summarize_supporting_pdf(
                    pdf_path,
                    document_type,
                )

                document_summaries.append(summary)

        # 3. Execute CrewAI supervisor workflow
        logger.info("Starting CrewAI supervisor workflow")

        state = kickoff_supervisor(
            applicant=applicant,
            statement_csv_path=str(csv_path),
            rule_code=rule_code or settings.default_rule_code,
            policy_question=policy_question,
        )

        logger.info("CrewAI supervisor workflow completed")

        # 4. Attach supporting document summaries
        state.supporting_documents = document_summaries

        # 5. Determine whether human review is required
        manual_review_reasons = []

        if id_document is None:
            manual_review_reasons.append(
                "Identity document was not uploaded."
            )

        if salary_slip is None:
            manual_review_reasons.append(
                "Salary slip was not uploaded."
            )

        if document_summaries:
            manual_review_reasons.append(
                "Supporting-document text has not been automatically "
                "reconciled with the applicant form; human verification "
                "is required."
            )

        manual_review_reasons.extend(
            note
            for document in document_summaries
            if document.extraction_status != "text_extracted"
            for note in document.notes
        )

        if manual_review_reasons:
            state.status = "needs_human_review"

            if state.memo is not None:
                state.memo.human_review_required = True
                state.memo.limitations.extend(manual_review_reasons)

            if state.review_report is not None:
                state.review_report.status = "human_review"
                state.review_report.issues.extend(manual_review_reasons)
                state.review_report.reviewer_summary += (
                    " Supporting documents need human verification."
                )

        # 6. Persist application case
        save_case(state)

        record_workflow_run(
            case_id=state.case_id,
            status=state.status,
            model_name=settings.gemini_chat_model,
        )

        logger.info(
            "Pre-screening completed for case ID: %s",
            state.case_id,
        )

        return state.model_dump(mode="json")

    except LookupError as exc:
        logger.exception("Required lending rule or policy data not found")

        raise HTTPException(
            status_code=404,
            detail="Required lending rule or policy data was not found.",
        ) from exc

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception("Loan pre-screening workflow failed")

        raise HTTPException(
            status_code=500,
            detail="Loan pre-screening workflow failed. Check server logs.",
        ) from exc

    finally:
        # Remove temporary uploaded files
        for path in temporary_paths:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                logger.exception(
                    "Could not remove temporary upload: %s",
                    path.name,
                )


@app.get("/applications/{case_id}")
def get_application(case_id: str) -> dict:
    try:
        state = load_case(case_id)
        return state.model_dump(mode="json")

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail="Application case not found.",
        ) from exc

    except Exception as exc:
        logger.exception(
            "Failed to retrieve application case: %s",
            case_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve the application case.",
        ) from exc


@app.post(
    "/applications/{case_id}/questions",
    response_model=ConversationAnswer,
)
def ask_case_question(
    case_id: str,
    request: CaseQuestion,
) -> ConversationAnswer:
    try:
        state = load_case(case_id)

        answer = answer_case_question(
            state,
            request.question,
        )

        return ConversationAnswer(
            case_id=case_id,
            answer=answer,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail="Application case not found.",
        ) from exc

    except Exception as exc:
        logger.exception(
            "Failed to answer question for case: %s",
            case_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Could not answer the case question.",
        ) from exc
