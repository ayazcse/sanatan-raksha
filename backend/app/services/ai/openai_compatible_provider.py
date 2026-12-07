"""
OpenAI-compatible provider — works against the real OpenAI API or any
self-hosted/third-party endpoint that implements the same chat-completions
and embeddings wire format (vLLM, Ollama's OpenAI-compatible mode, Groq,
together.ai, etc.), via `base_url`. Confirmed against openai==1.58.1's real
client (OpenAI(...).chat.completions.create / .embeddings.create) via
introspection, not guessed from memory.
"""
from openai import OpenAI

from app.services.ai.base import ChatMessage, EmbeddingProvider, LLMProvider, LLMProviderError, LLMResponse


class OpenAICompatibleLLMProvider(LLMProvider):
    provider_name = "openai_compatible"

    def __init__(self, api_key: str, base_url: str, model_name: str):
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model_name = model_name

    def generate(self, messages: list[ChatMessage], *, max_output_tokens: int) -> LLMResponse:
        try:
            response = self._client.chat.completions.create(
                model=self._model_name,
                messages=[{"role": m.role, "content": m.content} for m in messages],
                max_tokens=max_output_tokens,
            )
        except Exception as exc:  # noqa: BLE001
            raise LLMProviderError(f"OpenAI-compatible request failed: {exc}") from exc

        choice = response.choices[0]
        usage = response.usage
        return LLMResponse(
            text=choice.message.content or "",
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
            model_name=self._model_name,
        )


class OpenAICompatibleEmbeddingProvider(EmbeddingProvider):
    provider_name = "openai_compatible"
    dimension = 1536  # text-embedding-3-small's output size; override via config for other models

    def __init__(self, api_key: str, base_url: str, model_name: str):
        self._client = OpenAI(api_key=api_key, base_url=base_url)
        self._model_name = model_name

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            response = self._client.embeddings.create(model=self._model_name, input=texts)
        except Exception as exc:  # noqa: BLE001
            raise LLMProviderError(f"OpenAI-compatible embedding request failed: {exc}") from exc
        return [item.embedding for item in response.data]
