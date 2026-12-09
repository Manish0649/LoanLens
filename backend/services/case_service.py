"""PostgreSQL persistence for cases and follow-up conversation history."""
from datetime import datetime, timezone
from uuid import uuid4

from backend.database.connection import SessionLocal
from backend.database.models import ConversationMessage, LoanApplicationCase, WorkflowRun
from backend.schemas.state import LoanApplicationState


def save_case(state: LoanApplicationState) -> None:
    db = SessionLocal()
    try:
        record = db.get(LoanApplicationCase, state.case_id)
        payload = state.model_dump(mode="json")
        if record is None:
            record = LoanApplicationCase(
                case_id=state.case_id,
                applicant_id=state.applicant_profile.applicant_id if state.applicant_profile else state.case_id,
                status=state.status,
                state_json=payload,
            )
            db.add(record)
        else:
            record.status = state.status
            record.state_json = payload
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def load_case(case_id: str) -> LoanApplicationState:
    db = SessionLocal()
    try:
        record = db.get(LoanApplicationCase, case_id)
        if record is None:
            raise LookupError(f"Case not found: {case_id}")
        return LoanApplicationState.model_validate(record.state_json)
    finally:
        db.close()


def add_conversation_message(case_id: str, role: str, content: str) -> int:
    if role not in {"user", "assistant"}:
        raise ValueError("Conversation role must be user or assistant.")
    db = SessionLocal()
    try:
        if db.get(LoanApplicationCase, case_id) is None:
            raise LookupError(f"Case not found: {case_id}")
        message = ConversationMessage(case_id=case_id, role=role, content=content)
        db.add(message)
        db.commit()
        db.refresh(message)
        return message.message_id
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_conversation_history(case_id: str, limit: int = 20) -> list[dict]:
    if limit < 1 or limit > 100:
        raise ValueError("Conversation history limit must be between 1 and 100.")
    db = SessionLocal()
    try:
        rows = (
            db.query(ConversationMessage)
            .filter(ConversationMessage.case_id == case_id)
            .order_by(ConversationMessage.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {"role": row.role, "content": row.content, "created_at": row.created_at.isoformat()}
            for row in reversed(rows)
        ]
    finally:
        db.close()


def record_workflow_run(
    case_id: str, status: str, model_name: str,
    input_tokens: int | None = None, output_tokens: int | None = None,
    estimated_cost_usd: float | None = None,
) -> str:
    db = SessionLocal()
    run_id = f"run-{uuid4().hex}"
    try:
        db.add(WorkflowRun(
            run_id=run_id, case_id=case_id, status=status, model_name=model_name,
            input_tokens=input_tokens, output_tokens=output_tokens,
            estimated_cost_usd=estimated_cost_usd,
            completed_at=datetime.now(timezone.utc),
        ))
        db.commit()
        return run_id
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
