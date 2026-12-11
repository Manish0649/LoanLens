# LoanLens — Personal Loan Pre-Screening Assistant

LoanLens helps bank relationship managers pre-screen personal-loan applications. It validates applicant information, evaluates affordability using PostgreSQL lending rules, analyses bank-statement CSVs, retrieves policy evidence from Milvus Lite, drafts a memo, and independently reviews it.

**LoanLens does not approve or reject loans. A human reviewer always makes the final lending decision.**

The policy PDF currently included in `data/policies/` is synthetic demonstration material. Its thresholds are not real bank policy and must not be used for lending decisions.

## Architecture

- **CrewAI**: Supervisor entry point and workflow coordination. The cooperating components use the assignment names: Document Intake, Eligibility, Statement Analysis, Policy, Memo Writer and Reviewer.
- **LangChain**: Gemini chat/embedding integrations, prompts, structured output and RAG components.
- **Gemini**: configurable chat and embedding models.
- **PostgreSQL**: lending rules, application state, conversation history and workflow-run records.
- **Milvus Lite**: local policy vector store. Policy retrieval uses the manager's question plus focused searches for age, affordability, income verification, statement review, bounced payments, missing evidence, and human-review clauses. Results are deduplicated by stable chunk ID; raw vector distance is not presented as a confidence percentage.
- **Pandas**: bank-statement analysis.
- **PyMuPDF**: PDF text extraction with page metadata.
- **FastAPI**: backend API.
- **Streamlit**: relationship-manager UI.
- **Langfuse**: optional LangChain tracing and token/cost observability. LLM traces are grouped by application case ID so usage and cost can be inspected per case.
- **Pytest**: automated tests.

### Workflow

1. Applicant form JSON is validated into `ApplicantProfile`.
2. Eligibility, statement analysis and policy analysis run independently.
3. Memo Writer creates a structured pre-screening memo.
4. Reviewer checks figures, source citations, schema and narrative.
5. Failed review can trigger a bounded memo revision. Valid policy citations remain independently verifiable even when the case separately requires human review for missing documents or risk signals. Unresolved issues are escalated for human review.
6. The validated case and follow-up conversation are stored in PostgreSQL.

Financial figures in the memo are reconstructed from trusted service outputs and include source tool names and call IDs. Model-generated figures are not trusted.



### EMI and OTI calculation basis

The Eligibility service uses deterministic LangChain tools backed by Python `Decimal` calculations. For a reducing-balance loan:

- Monthly rate: `r = annual_interest_rate / (12 * 100)`.
- For a positive monthly rate: `EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)`.
- For zero interest: `EMI = P / n`.
- `P` is principal and `n` is tenure in months.
- EMI is rounded to two decimal places using `ROUND_HALF_UP`.

OTI is calculated as:

`OTI (%) = ((existing monthly obligations + proposed EMI) / monthly net income) * 100`

The annual rate is read from the active PostgreSQL lending rule. This is a reducing-balance calculation, not a flat-rate estimate.

### Showcase sample files

The `showcase/` folder contains synthetic, watermarked demonstration documents:
- `sample_identity_document.pdf` — optional ID upload in the Streamlit form.
- `sample_salary_slip.pdf` — optional salary-slip upload.
- `sample_bank_statement.csv` — required bank-statement upload.
- `sample_applicant.json` — example applicant form payload.
- `sample_lending_policy.pdf` — policy source document to ingest into Milvus before the demo.

All showcase documents are fictional and marked with an AI-generated demo stamp. This is not a person's signature or an institutional signature. They are not valid identity, employment, or lending documents.

## Setup

Use Python 3.12 (recommended) and PostgreSQL.

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure environment variables

If `.env` does not exist, copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

If you already have `.env`, **do not overwrite it**. Keep your existing `DATABASE_URL` and `GOOGLE_API_KEY`, then add the remaining settings shown in `.env.example` (especially `GEMINI_CHAT_MODEL`, `GEMINI_EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS`, and the Milvus settings).

Model names, embedding dimensions, Milvus settings, API settings, retrieval settings, retry limits and workflow limits are configurable there. Do not commit `.env`.

### 3. Create the PostgreSQL database

Create a database named `loanlens` in PostgreSQL, then initialize tables:

```powershell
python -m backend.database.init_db
```

For local demonstration only, you may set `SEED_DEMO_RULE=true` in `.env`. This inserts a synthetic example rule using the `DEMO_*` values. Do not enable this for real lending policies; insert approved bank rules through your bank's governed process.

### 4. Build the policy vector store

Copy `showcase/sample_lending_policy.pdf` to the configured `POLICY_PDF_PATH` (or update that setting). Set `MILVUS_COLLECTION=loanlens_policy_showcase_v2` in `.env` to use a fresh collection and avoid stale chunks from an older policy version. Then run the ingestion script:

```powershell
python -m scripts.ingest_policy
```

The vector database is local and ignored by Git. Re-ingestion should be performed only when the policy document is intentionally updated.

### 5. Start the API

```powershell
python -m backend.run_api
```

API health check: `http://127.0.0.1:8000/health`

Interactive API docs: `http://127.0.0.1:8000/docs`

### 6. Start Streamlit

Open a second terminal, activate the same virtual environment, then run:

```powershell
streamlit run frontend/app.py
```

The UI uses `LOANLENS_API_URL` from `.env` (default `http://127.0.0.1:8000`).

## API endpoints

- `GET /health` — health check.
- `POST /applications/pre-screen` — multipart form with `applicant_json`, `bank_statement` CSV, optional `id_document` and `salary_slip` PDFs, optional `rule_code` and `policy_question`.
- Supporting ID/salary PDFs are text-extracted locally; raw text is not sent to the LLM or persisted. Since the extracted fields are not automatically reconciled with the form, human verification is required.
- `GET /applications/{case_id}` — load saved case state.
- `POST /applications/{case_id}/questions` — ask a follow-up question using persisted case context.

## Tests

Run the existing and new automated tests from the project root:

```powershell
python -m pytest tests/ -v
```

Database integration tests require a reachable PostgreSQL database configured in `.env`. Tests that call live Gemini or Milvus services should be run separately and are not part of the fast unit-test suite.

## Important operational notes

- The app defaults to binding the API to localhost. Do not expose it to a public network without authentication, authorization, HTTPS, rate limiting, secure upload handling, retention controls and a security review.
- PII masking is best-effort. Do not use real applicant data until the bank's privacy, security and compliance requirements are reviewed.
- Store real policy documents only after approval and verify policy versions, effective dates and citations.
- Configure Langfuse keys only if tracing is enabled. Review the data-retention and redaction settings before sending any production telemetry. Case IDs are used as Langfuse session IDs for per-application usage/cost review.
- `data/uploads/`, `data/vector_db/`, `.env`, and database files are excluded from Git.
