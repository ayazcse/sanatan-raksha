"""
Provider-agnostic interfaces for Dharma AI.

Every concrete provider (Gemini, an OpenAI-compatible endpoint) implements
these two small interfaces. Nothing above this layer (the chat service, the
RAG retriever, the API routes) ever imports a provider SDK directly — they
only see `LLMProvider` / `EmbeddingProvider`, so adding a third provider
later is a one-file change.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ChatMessage:
    role: str  # "user" | "assistant" | "system"
    content: str


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int | None
    completion_tokens: int | None
    model_name: str


class LLMProviderError(Exception):
    """Raised when a configured provider's API call itself fails (network,
    auth, rate limit). Distinct from "not configured", which is checked
    before a provider is ever instantiated — see services/ai/factory.py."""


class LLMProvider(ABC):
    provider_name: str

    @abstractmethod
    def generate(self, messages: list[ChatMessage], *, max_output_tokens: int) -> LLMResponse:
        """Send the conversation to the model and return its reply."""


class EmbeddingProvider(ABC):
    provider_name: str
    dimension: int

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text, same order."""
