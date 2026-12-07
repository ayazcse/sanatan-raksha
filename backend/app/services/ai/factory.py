from app.core.config import Settings, get_settings
from app.services.ai.base import EmbeddingProvider, LLMProvider


def get_llm_provider(settings: Settings | None = None) -> LLMProvider | None:
    """Returns None (never raises) when AI is not configured — callers must
    check this and respond with a clear 503, never a fabricated answer."""
    settings = settings or get_settings()

    if settings.ai_provider == "gemini" and settings.gemini_api_key:
        from app.services.ai.gemini_provider import GeminiLLMProvider

        return GeminiLLMProvider(api_key=settings.gemini_api_key, model_name=settings.gemini_model)

    if (
        settings.ai_provider == "openai_compatible"
        and settings.openai_compatible_base_url
        and settings.openai_compatible_api_key
    ):
        from app.services.ai.openai_compatible_provider import OpenAICompatibleLLMProvider

        return OpenAICompatibleLLMProvider(
            api_key=settings.openai_compatible_api_key,
            base_url=settings.openai_compatible_base_url,
            model_name=settings.openai_compatible_model or "gpt-4o-mini",
        )

    return None


def get_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider | None:
    settings = settings or get_settings()

    if settings.embedding_provider == "gemini" and settings.gemini_api_key:
        from app.services.ai.gemini_provider import GeminiEmbeddingProvider

        return GeminiEmbeddingProvider(api_key=settings.gemini_api_key, model_name=settings.embedding_model)

    if (
        settings.embedding_provider == "openai_compatible"
        and settings.openai_compatible_base_url
        and settings.openai_compatible_api_key
    ):
        from app.services.ai.openai_compatible_provider import OpenAICompatibleEmbeddingProvider

        return OpenAICompatibleEmbeddingProvider(
            api_key=settings.openai_compatible_api_key,
            base_url=settings.openai_compatible_base_url,
            model_name=settings.embedding_model,
        )

    return None
