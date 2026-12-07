"""
Gemini provider — confirmed against google-generativeai==0.8.3's real public
API (genai.configure, genai.GenerativeModel.generate_content,
genai.embed_content) via introspection during development, not guessed from
memory. See docs/AI_RAG_GUIDE.md for configuration instructions.
"""
import google.generativeai as genai

from app.services.ai.base import ChatMessage, EmbeddingProvider, LLMProvider, LLMProviderError, LLMResponse

# Gemini has no "system" role distinct from "user"/"model" in the chat
# history format, so a leading system message is folded into
# system_instruction on the model itself rather than sent as a turn.
_ROLE_MAP = {"user": "user", "assistant": "model"}


class GeminiLLMProvider(LLMProvider):
    provider_name = "gemini"

    def __init__(self, api_key: str, model_name: str):
        genai.configure(api_key=api_key)
        self._model_name = model_name

    def generate(self, messages: list[ChatMessage], *, max_output_tokens: int) -> LLMResponse:
        system_messages = [m.content for m in messages if m.role == "system"]
        turn_messages = [m for m in messages if m.role != "system"]

        model = genai.GenerativeModel(
            model_name=self._model_name,
            system_instruction="\n\n".join(system_messages) if system_messages else None,
        )

        history = [
            {"role": _ROLE_MAP[m.role], "parts": [m.content]} for m in turn_messages[:-1] if m.role in _ROLE_MAP
        ]
        last_message = turn_messages[-1].content if turn_messages else ""

        try:
            chat = model.start_chat(history=history)
            response = chat.send_message(
                last_message,
                generation_config=genai.GenerationConfig(max_output_tokens=max_output_tokens),
            )
        except Exception as exc:  # noqa: BLE001 — surface any SDK/network failure uniformly
            raise LLMProviderError(f"Gemini request failed: {exc}") from exc

        usage = getattr(response, "usage_metadata", None)
        return LLMResponse(
            text=response.text,
            prompt_tokens=getattr(usage, "prompt_token_count", None) if usage else None,
            completion_tokens=getattr(usage, "candidates_token_count", None) if usage else None,
            model_name=self._model_name,
        )


class GeminiEmbeddingProvider(EmbeddingProvider):
    provider_name = "gemini"
    dimension = 768  # text-embedding-004's output size

    def __init__(self, api_key: str, model_name: str):
        genai.configure(api_key=api_key)
        self._model_name = model_name

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            result = genai.embed_content(
                model=f"models/{self._model_name}",
                content=texts,
                task_type="retrieval_document",
            )
        except Exception as exc:  # noqa: BLE001
            raise LLMProviderError(f"Gemini embedding request failed: {exc}") from exc

        embeddings = result["embedding"]
        # The SDK returns a flat list for a single string input and a list of
        # lists for a list input — normalise to always-list-of-lists.
        if texts and isinstance(embeddings[0], float):
            return [embeddings]
        return embeddings
