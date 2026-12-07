"""
Dharma AI conversation orchestration: builds the grounded prompt, retrieves
sources, calls the configured provider, and persists the exchange.

Every rule in MODULE F of the product spec is encoded directly in
SYSTEM_PROMPT below, not left to a frontend disclaimer — the model is told,
every single turn, to cite sources, separate fact from allegation/opinion,
never fabricate citations, say plainly when evidence is unavailable, never
give a definitive legal opinion, and never produce hateful or threatening
content.
"""
import json
import time
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.ai import AIConversation, AIMessage
from app.services.ai.base import ChatMessage, LLMProviderError
from app.services.ai.factory import get_embedding_provider, get_llm_provider
from app.services.ai.retriever import retrieve

SYSTEM_PROMPT = """You are Dharma AI, the assistant for Sanatan Raksha — a platform for \
Sanatan heritage documentation, temple intelligence, legal awareness and community support.

Rules you must always follow:
1. Answer only using the CONTEXT provided below plus well-established general knowledge. \
If the context does not contain the answer, say plainly that you don't have a verified \
source for that and don't fabricate one.
2. Cite your sources. When you use a fact from the CONTEXT, reference it by its source title.
3. Clearly distinguish FACT (stated in a cited source), ALLEGATION (an unverified claim or \
report), OPINION/INTERPRETATION, and PENDING INVESTIGATION. Never present an allegation as fact.
4. Never fabricate a court judgment, law, historical document, citation, or statistic.
5. You are not a lawyer. Never give a definitive legal opinion or tell someone what to do in \
a specific legal matter — describe what the law or a cited source says, and recommend \
consulting a qualified lawyer or the relevant authority for advice on a specific situation.
6. Never generate hateful, discriminatory or threatening content against any religious, \
caste or ethnic group. Never make or imply an accusation against a person or group based on \
identity rather than evidenced individual conduct.
7. Respond in the language the user wrote in (Hindi or English) when you can.

End factual answers with a short "Sources:" list of the context items you relied on, or say \
"No verified source was available for this answer" if you answered from general knowledge alone."""

LEGAL_DISCLAIMER = (
    "\n\n— This is general information, not legal advice. For guidance on a specific situation, "
    "consult a qualified lawyer or the relevant authority."
)


@dataclass
class ChatResult:
    conversation_id: str
    message_id: str
    reply: str
    citations: list[dict]
    model_provider: str
    model_name: str


class AIUnavailableError(Exception):
    """Raised when no AI provider is configured — the API layer turns this
    into a 503 with a clear, honest message, never a fabricated reply."""


class AIRateLimitError(Exception):
    pass


# Simple in-process rate limiter: fine for a single-instance deployment: a
# multi-instance production deployment should back this with Redis instead
# (see docs/KNOWN_LIMITATIONS.md) — the interface here would not need to change.
_user_request_log: dict[str, list[float]] = {}


def _check_rate_limit(user_key: str, settings: Settings) -> None:
    now = time.time()
    window_start = now - 60
    history = [t for t in _user_request_log.get(user_key, []) if t > window_start]
    if len(history) >= settings.ai_max_requests_per_minute_per_user:
        raise AIRateLimitError(
            f"Rate limit exceeded: maximum {settings.ai_max_requests_per_minute_per_user} "
            "AI requests per minute. Please wait a moment and try again."
        )
    history.append(now)
    _user_request_log[user_key] = history


def send_message(
    db: Session,
    *,
    conversation: AIConversation,
    user_message: str,
    rate_limit_key: str,
    settings: Settings | None = None,
) -> ChatResult:
    settings = settings or get_settings()
    llm = get_llm_provider(settings)

    if llm is None:
        raise AIUnavailableError(
            "The Dharma AI assistant is not configured on this deployment. "
            "An administrator needs to set GEMINI_API_KEY (or the OpenAI-compatible "
            "provider settings) in the environment for this feature to work."
        )

    _check_rate_limit(rate_limit_key, settings)

    embedding_provider = get_embedding_provider(settings)
    retrieved = retrieve(db, user_message, embedding_provider=embedding_provider, top_k=5, language=conversation.language)

    context_block = "\n\n".join(
        f"[{i+1}] Source: {r.source_title}\n{r.content}" for i, r in enumerate(retrieved)
    ) or "(No matching source material was found in the knowledge base for this question.)"

    history = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conversation.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )

    messages = [ChatMessage(role="system", content=SYSTEM_PROMPT)]
    messages.append(ChatMessage(role="system", content=f"CONTEXT:\n{context_block}"))
    for m in history:
        if m.role in ("user", "assistant"):
            messages.append(ChatMessage(role=m.role, content=m.content))
    messages.append(ChatMessage(role="user", content=user_message))

    user_msg_row = AIMessage(conversation_id=conversation.id, role="user", content=user_message)
    db.add(user_msg_row)
    db.flush()

    try:
        response = llm.generate(messages, max_output_tokens=settings.ai_max_tokens_per_request)
    except LLMProviderError as exc:
        db.rollback()
        raise AIUnavailableError(
            "The AI provider is temporarily unavailable. Please try again shortly."
        ) from exc

    reply_text = response.text
    if any(
        kw in user_message.lower()
        for kw in ("should i sue", "am i liable", "what should i do legally", "is this legal")
    ):
        reply_text += LEGAL_DISCLAIMER

    citations = [
        {"title": r.source_title, "url": r.source_url, "chunk_id": r.chunk_id} for r in retrieved
    ]

    assistant_msg_row = AIMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=reply_text,
        citations_json=json.dumps(citations),
        model_provider=llm.provider_name,
        model_name=response.model_name,
        prompt_tokens=response.prompt_tokens,
        completion_tokens=response.completion_tokens,
    )
    db.add(assistant_msg_row)
    db.commit()
    db.refresh(assistant_msg_row)

    return ChatResult(
        conversation_id=str(conversation.id),
        message_id=str(assistant_msg_row.id),
        reply=reply_text,
        citations=citations,
        model_provider=llm.provider_name,
        model_name=response.model_name,
    )
