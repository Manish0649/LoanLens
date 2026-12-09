"""Optional Langfuse callbacks for per-case tracing and usage attribution."""
from backend.config import get_settings


def langfuse_chain_config(session_id: str) -> dict:
    settings = get_settings()
    callbacks = []
    if settings.langfuse_public_key and settings.langfuse_secret_key:
        try:
            from langfuse.langchain import CallbackHandler
            callbacks.append(CallbackHandler())
        except ImportError:
            pass
    return {
        "callbacks": callbacks,
        "metadata": {
            "langfuse_session_id": session_id,
            "langfuse_environment": settings.environment,
            "case_id": session_id,
        },
    }
