"""Persistent follow-up Q&A over an existing application case."""
import json

from langchain_core.prompts import ChatPromptTemplate

from backend.agents.memo_agent import _build_evidence
from backend.schemas.state import LoanApplicationState
from backend.services.case_service import (
    add_conversation_message,
    get_conversation_history,
)
from backend.services.llm_service import get_chat_model
from backend.utils.pii import mask_applicant_pii, mask_pii
from backend.services.observability import langfuse_chain_config
from backend.config import get_settings


FOLLOWUP_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are LoanLens, an assistant for bank relationship managers.
Answer follow-up questions using only the saved, validated application evidence
and conversation history. Do not invent facts or lending policy. Do not approve,
reject, or promise a loan. State when information is unavailable and when human
review is required. This is decision support, not a final lending decision."""),
    ("human", """Saved case evidence:
{evidence}

Recent conversation:
{history}

Question:
{question}
"""),
])


def answer_case_question(state: LoanApplicationState, question: str) -> str:
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")
    history = get_conversation_history(state.case_id, limit=get_settings().conversation_history_limit)
    safe_history = [
        {
            "role": item["role"],
            "content": mask_applicant_pii(
                item["content"],
                state.applicant_profile.full_name if state.applicant_profile else None,
                state.applicant_profile.employer_name if state.applicant_profile else None,
            ),
        }
        for item in history
    ]
    evidence = _build_evidence(state)
    chain = FOLLOWUP_PROMPT | get_chat_model()
    response = chain.invoke({
        "evidence": json.dumps(evidence, ensure_ascii=False, default=str),
        "history": json.dumps(safe_history, ensure_ascii=False),
        "question": mask_applicant_pii(
            question.strip(),
            state.applicant_profile.full_name if state.applicant_profile else None,
            state.applicant_profile.employer_name if state.applicant_profile else None,
        ),
    }, config=langfuse_chain_config(state.case_id))
    answer = response.content
    if isinstance(answer, list):
        answer = " ".join(str(part.get("text", part)) if isinstance(part, dict) else str(part) for part in answer)
    answer = str(answer).strip()
    add_conversation_message(state.case_id, "user", mask_pii(question.strip()))
    add_conversation_message(state.case_id, "assistant", mask_pii(answer))
    return answer
