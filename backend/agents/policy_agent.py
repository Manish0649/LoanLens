
from langchain_core.prompts import ChatPromptTemplate

from backend.config import get_settings
from backend.schemas.policy import PolicyFindings
from backend.services.llm_service import get_chat_model
from backend.services.policy_retrieval_service import (
    retrieve_policy_context,
)
from backend.services.observability import langfuse_chain_config
from backend.utils.pii import mask_pii


POLICY_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """
You are the Policy Agent in LoanLens.

Your responsibility is to analyse loan applications against
the supplied lending policy evidence.

STRICT RULES:
1. Use only the supplied policy chunks as evidence.
2. Never invent policy rules, thresholds, or requirements.
3. If evidence is insufficient, explicitly state that.
4. Every citation must refer to a supplied chunk.
5. Copy document name, page number, section and chunk ID exactly when supplied.
6. The citation excerpt must be copied exactly from its chunk.
7. Distinguish direct policy requirements from interpretation.
8. Flag incomplete, conflicting, or insufficient evidence
   for manual review.
9. Never approve or reject a loan application.
10. This synthetic policy is for development only.

Return findings using the required structured schema.
        """,
    ),
    (
        "human",
        """
Applicant ID: {applicant_id}

Policy question:
{question}

Retrieved policy evidence:
{policy_context}

Analyse the question using only this evidence.

Validation feedback from previous attempt:
{validation_feedback}
        """,
    ),
])


def validate_policy_citations(
    findings: PolicyFindings,
    retrieved_chunks: list[dict],
) -> PolicyFindings:
    """Keep only citations verified against retrieved chunks."""

    verified_citations = []
    invalid_citation_found = False

    for citation in findings.citations:
        matching_chunk = next(
            (
                chunk
                for chunk in retrieved_chunks
                if chunk["chunk_id"] == citation.chunk_id
            ),
            None,
        )

        if matching_chunk is None:
            invalid_citation_found = True
            continue

        is_valid = (
            citation.document_name == matching_chunk["document_name"]
            and citation.page_number == matching_chunk["page_number"]
            and (
                not citation.section
                or not matching_chunk.get("section")
                or citation.section == matching_chunk["section"]
            )
            and citation.excerpt.strip()
            in matching_chunk["content"]
        )

        if is_valid:
            verified_citations.append(citation)
        else:
            invalid_citation_found = True

    if invalid_citation_found:
        findings.findings.append(
            "One or more citations failed source verification."
        )

    if not verified_citations:
        findings.findings.append(
            "No verifiable policy citations are available."
        )

    findings.citations = verified_citations

    if invalid_citation_found or not verified_citations:
        findings.requires_manual_review = True

    return findings


def analyse_policy(
    applicant_id: str,
    question: str,
    k: int | None = None,
) -> PolicyFindings:
    """Retrieve policy evidence and generate validated findings."""

    if not applicant_id or len(applicant_id.strip()) < 2:
        raise ValueError("Invalid applicant ID.")

    if not question or not question.strip():
        raise ValueError("Policy question cannot be empty.")

    settings = get_settings()
    retrieved_chunks = retrieve_policy_context(
        question=question,
        k=settings.policy_retrieval_k if k is None else k,
    )

    if not retrieved_chunks:
        return PolicyFindings(
            applicant_id=applicant_id,
            findings=["No relevant policy evidence was retrieved."],
            requires_manual_review=True,
        )

    policy_context = "\n\n".join(
        [
            (
                f"Document: {chunk['document_name']}\n"
                f"Page: {chunk['page_number']}\\n"
                f"Section: {chunk.get('section') or 'Not specified'}\\n"
                f"Chunk ID: {chunk['chunk_id']}\\n"
                f"Content:\n{chunk['content']}"
            )
            for chunk in retrieved_chunks
        ]
    )

    model = get_chat_model()

    structured_model = model.with_structured_output(
        PolicyFindings,
        method="json_schema",
    )

    chain = POLICY_PROMPT | structured_model

    settings = get_settings()
    feedback = "None"
    findings = None
    last_error: Exception | None = None

    for attempt in range(settings.structured_output_retries + 1):
        try:
            findings = chain.invoke({
                "applicant_id": applicant_id,
                "question": mask_pii(question),
                "policy_context": mask_pii(policy_context),
                "validation_feedback": feedback,
            }, config=langfuse_chain_config(applicant_id))

            if findings.applicant_id != applicant_id:
                raise ValueError("Policy Agent returned an incorrect applicant ID.")

            findings = validate_policy_citations(findings, retrieved_chunks)
            citation_failure = any(
                "failed source verification" in item.lower()
                or "no verifiable policy citations" in item.lower()
                for item in findings.findings
            )
            if citation_failure and attempt < settings.structured_output_retries:
                feedback = (
                    "The previous output contained citations that did not exactly "
                    "match the retrieved evidence. Use only exact source excerpts, "
                    "document names, page numbers and chunk IDs."
                )
                findings = None
                continue
            break
        except Exception as exc:
            last_error = exc
            feedback = (
                f"Attempt {attempt + 1} failed validation: {type(exc).__name__}. "
                "Return a schema-valid PolicyFindings object with the exact applicant ID."
            )
            findings = None

    if findings is None:
        raise RuntimeError(
            "Policy Agent failed structured validation after the configured retries."
        ) from last_error
    return findings
