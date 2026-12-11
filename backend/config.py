"""Central application configuration loaded from environment variables.

All non-secret runtime settings live here. A local .env file is loaded for
development; production deployments should inject environment variables.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return default if value is None or not value.strip() else int(value)


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "LoanLens")
    environment: str = os.getenv("APP_ENV", "development")
    debug: bool = _get_bool("APP_DEBUG", False)

    database_url: str | None = os.getenv("DATABASE_URL")
    google_api_key: str | None = os.getenv("GOOGLE_API_KEY")

    gemini_chat_model: str = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")
    gemini_embedding_model: str = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
    embedding_dimensions: int = _get_int("EMBEDDING_DIMENSIONS", 768)
    llm_max_retries: int = _get_int("LLM_MAX_RETRIES", 2)
    llm_timeout_seconds: int = _get_int("LLM_TIMEOUT_SECONDS", 45)

    milvus_uri: str = os.getenv(
        "LOANLENS_MILVUS_URI",
        str(PROJECT_ROOT / "data" / "vector_db" / "loanlens_milvus.db"),
    )
    milvus_collection: str = os.getenv("MILVUS_COLLECTION", "loanlens_policy_showcase_v2")
    milvus_index_type: str = os.getenv("MILVUS_INDEX_TYPE", "AUTOINDEX")
    milvus_metric_type: str = os.getenv("MILVUS_METRIC_TYPE", "COSINE")

    policy_pdf_path: str = os.getenv(
        "POLICY_PDF_PATH",
        str(PROJECT_ROOT / "data" / "policies" / "LoanLens_Synthetic_Lending_Policy.pdf"),
    )
    policy_chunk_size: int = _get_int("POLICY_CHUNK_SIZE", 800)
    policy_chunk_overlap: int = _get_int("POLICY_CHUNK_OVERLAP", 120)
    policy_retrieval_k: int = _get_int("POLICY_RETRIEVAL_K", 4)

    upload_directory: str = os.getenv("UPLOAD_DIRECTORY", str(PROJECT_ROOT / "data" / "uploads"))
    max_upload_mb: int = _get_int("MAX_UPLOAD_MB", 15)

    api_host: str = os.getenv("API_HOST", "127.0.0.1")
    api_port: int = _get_int("API_PORT", 8000)
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:8501")

    streamlit_api_url: str = os.getenv("LOANLENS_API_URL", "http://127.0.0.1:8000")

    langfuse_public_key: str | None = os.getenv("LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str | None = os.getenv("LANGFUSE_SECRET_KEY")
    langfuse_host: str = os.getenv("LANGFUSE_BASE_URL", os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com"))

    default_rule_code: str = os.getenv("DEFAULT_LENDING_RULE_CODE", "PERSONAL_LOAN_STANDARD")
    memo_max_retries: int = min(max(_get_int("MEMO_MAX_RETRIES", 2), 0), 2)
    structured_output_retries: int = min(max(_get_int("STRUCTURED_OUTPUT_RETRIES", 2), 0), 3)
    crewai_max_tokens: int = _get_int("CREWAI_MAX_TOKENS", 4096)
    crewai_max_iterations: int = _get_int("CREWAI_MAX_ITERATIONS", 2)
    workflow_max_parallel_tasks: int = _get_int("WORKFLOW_MAX_PARALLEL_TASKS", 3)
    conversation_history_limit: int = _get_int("CONVERSATION_HISTORY_LIMIT", 20)
    api_workflow_timeout_seconds: int = _get_int("API_WORKFLOW_TIMEOUT_SECONDS", 180)
    api_chat_timeout_seconds: int = _get_int("API_CHAT_TIMEOUT_SECONDS", 60)
    seed_demo_rule: bool = _get_bool("SEED_DEMO_RULE", False)
    demo_annual_interest_rate: float = float(os.getenv("DEMO_ANNUAL_INTEREST_RATE", "12.0"))
    demo_max_oti_ratio: float = float(os.getenv("DEMO_MAX_OTI_RATIO", "50.0"))
    demo_min_age: int = _get_int("DEMO_MIN_AGE", 21)
    demo_max_age: int = _get_int("DEMO_MAX_AGE", 60)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one immutable settings object for the current process."""
    return Settings()
