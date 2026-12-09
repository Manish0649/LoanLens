from langchain_google_genai import ChatGoogleGenerativeAI

from backend.config import get_settings


def get_chat_model() -> ChatGoogleGenerativeAI:
    """Create the configured Gemini chat model."""
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing from the .env file.")

    return ChatGoogleGenerativeAI(
        model=settings.gemini_chat_model,
        google_api_key=settings.google_api_key,
        max_retries=settings.llm_max_retries,
        timeout=settings.llm_timeout_seconds,
    )
