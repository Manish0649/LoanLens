"""Streamlit interface for the LoanLens relationship-manager workflow."""
import json
import sys
from pathlib import Path

import requests
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import get_settings

settings = get_settings()
API_URL = settings.streamlit_api_url.rstrip("/")

st.set_page_config(page_title="LoanLens", page_icon="🏦", layout="wide")
st.title("🏦 LoanLens")
st.caption("Personal loan pre-screening assistant · Human decision required")

if "case_id" not in st.session_state:
    st.session_state.case_id = None
if "case_data" not in st.session_state:
    st.session_state.case_data = None


def show_case(data: dict) -> None:
    memo = data.get("memo") or {}
    review = data.get("review_report") or {}
    st.subheader("Pre-screening result")
    st.info("This is a decision-support report only. A human reviewer must make the final lending decision.")
    col1, col2, col3 = st.columns(3)
    col1.metric("Workflow status", data.get("status", "unknown").replace("_", " ").title())
    col2.metric("Risk assessment", memo.get("recommendation", "not available").replace("_", " ").title())
    col3.metric("Reviewer status", review.get("status", "not reviewed").replace("_", " ").title())

    st.markdown("### Executive summary")
    st.write(memo.get("executive_summary", "No memo generated."))
    for title, key in [
        ("Eligibility", "eligibility_summary"),
        ("Bank statement analysis", "statement_summary"),
        ("Policy analysis", "policy_summary"),
    ]:
        st.markdown(f"### {title}")
        st.write(memo.get(key, "Not available."))

    if memo.get("key_findings"):
        st.markdown("### Key findings")
        for item in memo["key_findings"]:
            st.write(f"- {item}")
    if memo.get("figures"):
        st.markdown("### Traceable figures")
        st.dataframe(memo["figures"], use_container_width=True, hide_index=True)
    if memo.get("citations"):
        st.markdown("### Policy citations")
        for citation in memo["citations"]:
            st.write(
                f"{citation.get('document_name')} · page {citation.get('page_number')} "
                f"· {citation.get('section') or 'Section not specified'}"
            )
            st.caption(citation.get("excerpt", ""))
    if memo.get("limitations"):
        st.markdown("### Limitations")
        for item in memo["limitations"]:
            st.warning(item)
    if review.get("issues"):
        st.markdown("### Reviewer observations")
        for item in review["issues"]:
            st.warning(item)
    if data.get("supporting_documents"):
        st.markdown("### Supporting documents")
        for document in data["supporting_documents"]:
            st.write(
                f"{document.get('document_type')} · {document.get('document_name')} · "
                f"{document.get('page_count')} page(s) · {document.get('extraction_status')}"
            )
            for note in document.get("notes", []):
                st.caption(note)
    st.caption(f"Case ID: {data.get('case_id')} · Human review required: {memo.get('human_review_required', True)}")


with st.sidebar:
    st.header("Existing case")
    case_id_input = st.text_input("Load case ID", value=st.session_state.case_id or "")
    if st.button("Load case", use_container_width=True) and case_id_input.strip():
        try:
            response = requests.get(f"{API_URL}/applications/{case_id_input.strip()}", timeout=30)
            response.raise_for_status()
            st.session_state.case_data = response.json()
            st.session_state.case_id = case_id_input.strip()
        except requests.RequestException as exc:
            st.error(f"Could not load case: {exc}")


tab_new, tab_result, tab_chat = st.tabs(["New pre-screening", "Case result", "Follow-up Q&A"])

with tab_new:
    st.subheader("Applicant details")
    with st.form("application_form"):
        applicant_id = st.text_input("Application / applicant ID", placeholder="LN-1002")
        full_name = st.text_input("Applicant full name")
        age = st.number_input("Age", min_value=18, max_value=100, value=28)
        employment_type = st.selectbox("Employment type", ["salaried", "self-employed"])
        employer_name = st.text_input("Employer / business name (optional)")
        monthly_income = st.number_input("Monthly net income (₹)", min_value=1.0, value=65000.0, step=1000.0)
        existing_obligations = st.number_input("Existing monthly obligations (₹)", min_value=0.0, value=12000.0, step=500.0)
        loan_amount = st.number_input("Requested loan amount (₹)", min_value=1.0, value=500000.0, step=10000.0)
        tenure = st.number_input("Requested tenure (months)", min_value=1, max_value=84, value=48)
        rule_code = st.text_input("Lending rule code", value=settings.default_rule_code)
        policy_question = st.text_area("Policy question (optional)", value="")
        statement_file = st.file_uploader("Bank statement CSV", type=["csv"])
        id_file = st.file_uploader("Identity document PDF (optional)", type=["pdf"])
        salary_file = st.file_uploader("Salary slip PDF (optional)", type=["pdf"])
        submitted = st.form_submit_button("Run pre-screening", type="primary", use_container_width=True)

    if submitted:
        if not applicant_id.strip() or not full_name.strip() or statement_file is None:
            st.error("Applicant ID, full name and bank statement CSV are required.")
        else:
            applicant = {
                "applicant_id": applicant_id.strip(),
                "full_name": full_name.strip(),
                "age": int(age),
                "employment_type": employment_type,
                "employer_name": employer_name.strip() or None,
                "monthly_net_income": str(monthly_income),
                "existing_monthly_obligations": str(existing_obligations),
                "requested_loan_amount": str(loan_amount),
                "requested_tenure_months": int(tenure),
            }
            with st.spinner("Running validated analysis and independent review..."):
                try:
                    response = requests.post(
                        f"{API_URL}/applications/pre-screen",
                        data={
                            "applicant_json": json.dumps(applicant),
                            "rule_code": rule_code,
                            "policy_question": policy_question,
                        },
                        files={
                            "bank_statement": (statement_file.name, statement_file.getvalue(), "text/csv"),
                            **(
                                {"id_document": (id_file.name, id_file.getvalue(), "application/pdf")}
                                if id_file is not None else {}
                            ),
                            **(
                                {"salary_slip": (salary_file.name, salary_file.getvalue(), "application/pdf")}
                                if salary_file is not None else {}
                            ),
                        },
                        timeout=settings.api_workflow_timeout_seconds,
                    )
                    response.raise_for_status()
                    st.session_state.case_data = response.json()
                    st.session_state.case_id = st.session_state.case_data["case_id"]
                    st.success("Pre-screening completed.")
                except requests.RequestException as exc:
                    detail = ""
                    if getattr(exc, "response", None) is not None:
                        detail = exc.response.text[:1000]
                    st.error(f"Pre-screening failed: {exc} {detail}")

with tab_result:
    if st.session_state.case_data:
        show_case(st.session_state.case_data)
    else:
        st.info("Run a new pre-screening or load an existing case.")

with tab_chat:
    st.subheader("Ask a follow-up question")
    st.caption("Conversation history is saved with the case in PostgreSQL.")
    if not st.session_state.case_id:
        st.info("Load or create a case first.")
    else:
        question = st.text_area("Question about this application")
        if st.button("Ask LoanLens", type="primary") and question.strip():
            try:
                response = requests.post(
                    f"{API_URL}/applications/{st.session_state.case_id}/questions",
                    json={"question": question},
                    timeout=settings.api_chat_timeout_seconds,
                )
                response.raise_for_status()
                st.write(response.json()["answer"])
            except requests.RequestException as exc:
                st.error(f"Could not answer question: {exc}")
