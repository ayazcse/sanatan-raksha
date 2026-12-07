"""
RAG retrieval over `document_chunks`.

Two retrieval modes, chosen automatically based on configuration — Dharma AI
always cites sources regardless of which mode served them:

  1. Semantic (embedding-based): used when an embedding provider is
     configured. The query is embedded with the same model used to embed
     the corpus (see ai/ingestion/ingest_documents.py), and chunks are
     ranked by cosine similarity. On PostgreSQL with pgvector this could be
     pushed into the database via the `<->` operator for speed at scale;
     for this MVP (and to work identically on the SQLite dev backend) the
     comparison is done in Python, which is fine at the corpus sizes a
     freshly seeded instance will have.

  2. Lexical (TF-IDF): used when no embedding provider is configured, so
     retrieval still works — and still cites real sources — without any AI
     credentials at all. This is what backs a self-hosted deployment that
     hasn't configured Gemini/OpenAI keys.
"""
import math
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai import DocumentChunk
from app.services.ai.base import EmbeddingProvider


@dataclass
class RetrievedChunk:
    chunk_id: str
    source_title: str
    source_url: str | None
    content: str
    score: float


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve(
    db: Session,
    query: str,
    *,
    embedding_provider: EmbeddingProvider | None,
    top_k: int = 5,
    language: str | None = None,
) -> list[RetrievedChunk]:
    stmt = select(DocumentChunk)
    if language:
        stmt = stmt.where(DocumentChunk.language == language)
    chunks = db.execute(stmt).scalars().all()

    if not chunks:
        return []

    if embedding_provider is not None:
        embedded_chunks = [c for c in chunks if c.embedding]
        if embedded_chunks:
            query_vector = embedding_provider.embed([query])[0]
            scored = [
                (c, _cosine(query_vector, c.embedding)) for c in embedded_chunks
            ]
            scored.sort(key=lambda pair: pair[1], reverse=True)
            return [
                RetrievedChunk(
                    chunk_id=str(c.id), source_title=c.source_title, source_url=c.source_url,
                    content=c.content, score=score,
                )
                for c, score in scored[:top_k]
            ]
        # Fall through to lexical search if no chunk has an embedding yet
        # (e.g. an embedding provider was just enabled but ingestion hasn't
        # re-run) — degrade gracefully rather than returning nothing.

    corpus = [c.content for c in chunks]
    vectorizer = TfidfVectorizer(stop_words="english", max_features=20000)
    try:
        matrix = vectorizer.fit_transform(corpus + [query])
    except ValueError:
        # Empty vocabulary (e.g. corpus is all stop-words/too short) — no
        # meaningful lexical match is possible.
        return []

    query_vec = matrix[-1]
    corpus_matrix = matrix[:-1]
    similarities = cosine_similarity(query_vec, corpus_matrix)[0]

    ranked = sorted(zip(chunks, similarities), key=lambda pair: pair[1], reverse=True)
    return [
        RetrievedChunk(
            chunk_id=str(c.id), source_title=c.source_title, source_url=c.source_url,
            content=c.content, score=float(score),
        )
        for c, score in ranked[:top_k]
        if score > 0
    ]
