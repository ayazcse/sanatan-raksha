# Dharma AI / RAG Guide

Dharma AI (Module F) is the platform's grounded Q&A assistant. This document explains how its
retrieval-augmented generation (RAG) pipeline actually works in this codebase — verified by reading
`backend/app/services/ai/` and `ai/ingestion/ingest_documents.py` directly — and how to configure a
real AI provider for it. **Its defining property is that it never fakes an answer**: with no
provider configured, it still retrieves and cites real sources via lexical search, and it refuses
(with a clear `503`) rather than inventing a generated answer when generation itself isn't
available.

## Architecture overview

```
User message
    │
    ▼
POST /ai/conversations/{id}/messages  (app/api/v1/ai_chat.py)
    │
    ▼
chat_service.send_message()  (app/services/ai/chat_service.py)
    │
    ├─ 1. Rate-limit check (in-process, per user — see docs/SECURITY.md)
    │
    ├─ 2. retriever.retrieve()  (app/services/ai/retriever.py)
    │       │
    │       ├─ Embedding provider configured? → cosine similarity over
    │       │   document_chunks.embedding (semantic search)
    │       │
    │       └─ Not configured, or no chunk has an embedding yet? → TF-IDF +
    │           cosine similarity over document_chunks.content (lexical search)
    │
    ├─ 3. Build a grounded prompt: SYSTEM_PROMPT + "CONTEXT:" block (the
    │       retrieved chunks, each citable by source title) + conversation
    │       history + the new user message
    │
    ├─ 4. LLM provider configured?
    │       ├─ No  → raise AIUnavailableError → API layer returns 503 with a
    │       │          plain-language "not configured" message. No chunk
    │       │          retrieval result is ever passed off as a generated answer.
    │       └─ Yes → llm.generate(...) → real model call → reply text
    │
    └─ 5. Persist both the user message and the assistant reply
            (with citations_json, model_provider, model_name) to ai_messages
```

Both retrieval and generation are behind provider-agnostic interfaces
(`app/services/ai/base.py`: `EmbeddingProvider`, `LLMProvider`), so the orchestration code in
`chat_service.py` and `retriever.py` never imports a vendor SDK directly — only
`app/services/ai/factory.py` does, and only once a provider is actually configured. Adding a third
provider is a one-file addition to `factory.py` plus a new `*_provider.py`, not a rewrite of the
pipeline.

## The two retrieval modes

### 1. Lexical retrieval (TF-IDF) — always available, zero credentials required

Implemented in `retriever.retrieve()`: a `TfidfVectorizer(stop_words="english", max_features=20000)`
is fit over every `document_chunks.content` value plus the query, and chunks are ranked by cosine
similarity (`sklearn.metrics.pairwise.cosine_similarity`). This is what actually serves every
Dharma AI retrieval in a deployment that hasn't set `GEMINI_API_KEY` or the OpenAI-compatible
embedding settings — and it still returns real, citable chunks with real `source_title`/`source_url`
values, because `document_chunks` is populated by `ai/ingestion/ingest_documents.py` regardless of
whether embeddings are enabled.

This mode is also the automatic fallback within a configured deployment: if an embedding provider
is set but no chunk has been embedded yet (for example, embeddings were just turned on but
`ingest_documents.py` hasn't been re-run), `retrieve()` falls through to TF-IDF rather than
returning an empty result.

### 2. Semantic retrieval (embeddings) — used once an embedding provider is configured

When `get_embedding_provider()` returns a provider, the user's query is embedded with the same
model used to embed the corpus, and chunks are ranked by cosine similarity over their stored
`embedding` vectors (computed in Python in `retriever._cosine()` for portability across the SQLite
dev backend and PostgreSQL+pgvector). On PostgreSQL in production, this comparison could be pushed
into the database with pgvector's `<->` operator for speed at larger corpus sizes — the current
Python-side comparison is correct but not optimized for scale; see
`docs/KNOWN_LIMITATIONS.md`/`docs/DATABASE_SCHEMA.md` for the pgvector vs. SQLite-JSON column
mechanics (`app/models/vector_type.py`).

## Generation: the system prompt's actual safety rules

The full `SYSTEM_PROMPT` lives in `backend/app/services/ai/chat_service.py` and is sent on every
single turn — it is not a one-time instruction the model can drift away from over a long
conversation. Its seven rules, verified from the source:

1. Answer only from the supplied CONTEXT plus well-established general knowledge; say plainly when
   there's no verified source rather than fabricating one.
2. Cite sources by title when a CONTEXT fact is used.
3. Separate **FACT** (in a cited source), **ALLEGATION** (an unverified claim/report), **OPINION /
   INTERPRETATION**, and **PENDING INVESTIGATION** — never present an allegation as fact.
4. Never fabricate a court judgment, law, historical document, citation, or statistic.
5. Never give a definitive legal opinion on a specific situation — describe what a cited source
   says and recommend a qualified lawyer or the relevant authority.
6. Never generate hateful, discriminatory, or threatening content against a religious, caste, or
   ethnic group, and never imply an accusation against a person or group based on identity rather
   than evidenced individual conduct — this is the same structural safety principle enforced
   elsewhere in the schema (see `docs/DATABASE_SCHEMA.md`'s note on `incident_reports`), restated
   here at the prompt level because Dharma AI is a generative surface, not a static schema.
7. Respond in the language the user wrote in (Hindi or English) where possible.

A keyword-triggered `LEGAL_DISCLAIMER` is appended automatically when the user's message matches
patterns like "should I sue", "am I liable", "what should I do legally", or "is this legal" — a
second, mechanical layer behind rule 5, not a replacement for it.

**What this prompt cannot guarantee:** an LLM following a system prompt is a strong mitigation, not
a proof. There is no output-side classifier currently checking a generated reply against these
rules before it's returned to the user (see `docs/SECURITY.md` for what automated safeguards do and
don't exist). Treat this as the honest current state, not a claimed guarantee.

## Building the retrieval corpus: `ai/ingestion/ingest_documents.py`

This script populates `document_chunks` from the two seedable source tables:

- **`legal_resources`** → one chunk (or more, if long) per resource, from `"{title}. {short_explanation}"`
- **`temples`** → one chunk (or more) per temple, from name/district/state + `historical_background`
  + `architecture_details`

Chunking is simple length-based wrapping (`textwrap.wrap`, `CHUNK_SIZE_CHARS = 800`) — adequate for
the short-form seeded records in this MVP, but a corpus of long-form documents (e.g. once Module H's
heritage document archive exists — see `docs/KNOWN_LIMITATIONS.md`) would need a smarter,
structure-aware splitter.

If an embedding provider is configured at ingestion time, each chunk is embedded in batches of 20
and `embedding`/`embedding_model`/`embedded_at` are set; if not, those columns stay `NULL` and the
chunk is retrieved lexically instead — ingestion itself never blocks on AI configuration. The script
is safe to re-run: chunks for a given `(source_table, source_id)` are deleted and replaced, never
duplicated.

```bash
# From repo root, with the backend venv active and DATABASE_URL pointed at
# your database (and any AI provider env vars already set, if you want
# semantic embeddings computed during this run):
DATABASE_URL=sqlite:///./backend/dev.db python ai/ingestion/ingest_documents.py
```

Run this once after `scripts/seed_data.py` (or after adding/editing real temple or legal records),
and again any time you turn on an embedding provider for the first time, so existing chunks get
embedded rather than staying lexical-only.

## Configuring a real provider

Dharma AI ships with two provider integrations, both implemented in
`backend/app/services/ai/`: `gemini_provider.py` (Google Gemini, used for both chat and embeddings)
and `openai_compatible_provider.py` (any OpenAI-compatible chat/embeddings API). Set these in `.env`
(see `.env.example`, reproduced here for convenience):

```bash
AI_PROVIDER=gemini                   # gemini | openai_compatible | none
GEMINI_API_KEY=                      # required if AI_PROVIDER=gemini
GEMINI_MODEL=gemini-2.0-flash

OPENAI_COMPATIBLE_BASE_URL=          # required if AI_PROVIDER=openai_compatible
OPENAI_COMPATIBLE_API_KEY=
OPENAI_COMPATIBLE_MODEL=

EMBEDDING_PROVIDER=gemini            # gemini | openai_compatible | none — independent of AI_PROVIDER
EMBEDDING_MODEL=text-embedding-004

AI_MAX_REQUESTS_PER_MINUTE_PER_USER=10
AI_MAX_TOKENS_PER_REQUEST=2048
```

Notes verified against `backend/app/core/config.py`:

- `AI_PROVIDER` and `EMBEDDING_PROVIDER` are independent settings — you can, for example, use
  Gemini for chat generation while leaving embeddings off (`EMBEDDING_PROVIDER=none`), in which case
  retrieval stays lexical (TF-IDF) even though generation works.
- `Settings.is_ai_configured` (what `GET /ai/status` reports to the frontend) is `True` only when
  the provider actually selected by `AI_PROVIDER` has its required keys/URL set — setting
  `GEMINI_API_KEY` while `AI_PROVIDER=openai_compatible` does **not** count as configured.
- No GEMINI_API_KEY, OpenAI-compatible credentials, or any other AI credential is present in this
  repository or its `.env.example` (which only ever contains the literal placeholder blanks shown
  above) — this platform has been built and tested entirely in its "not configured" / lexical-only
  state. **No claim is made anywhere in this documentation that semantic (embedding-based) retrieval
  or live LLM generation has been tested against a real provider in this project's history** — only
  the TF-IDF fallback path and the honest-503 "not configured" path have been exercised by the test
  suite and the manual E2E verification described in `docs/TESTING_REPORT.md`. Anyone enabling a
  real provider should re-verify both paths (`GET /ai/status` reporting `configured: true`, and an
  actual chat round-trip) before relying on them.

## What the frontend does with this

The frontend calls `GET /ai/status` before rendering the chat composer. When `configured: false`,
it shows a plain "Dharma AI is not configured on this deployment" state rather than a chat box that
would silently fail or (worse) look functional while returning errors — this is the UI-side half of
the "never fake it" principle; the API-side half is `AIUnavailableError` → `503` in
`chat_service.py`.

## Known gaps (see `docs/KNOWN_LIMITATIONS.md` for the full list)

- Embedding-based retrieval has no automated test coverage in this repository, since no AI provider
  has been configured during development — only the TF-IDF path and the "not configured" path are
  covered by `backend/tests/`.
- The Python-side cosine-similarity loop in `retriever.py` is not optimized for a large corpus; a
  production deployment on PostgreSQL+pgvector with a large document set should push the similarity
  computation into SQL via pgvector's operators.
- There is no output-side moderation/safety classifier on generated replies — the system prompt is
  the only enforcement mechanism for Dharma AI's content rules today.
