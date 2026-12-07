#!/usr/bin/env python3
"""
Chunk and index source records into `document_chunks` for Dharma AI's RAG
retrieval (see backend/app/services/ai/retriever.py).

What this does:
  1. Reads LegalResource and Temple rows that have citable text.
  2. Splits each into one or more chunks (simple paragraph/length-based
     chunking — adequate for the short-form records this MVP seeds; a
     larger corpus of long documents would want a smarter splitter).
  3. Writes a DocumentChunk row per chunk, carrying the source table/id,
     title and URL so the chat service can always cite its source.
  4. If an embedding provider is configured (GEMINI_API_KEY or the
     OpenAI-compatible settings in .env), embeds each chunk and stores the
     vector. If not configured, leaves `embedding` null — the retriever
     automatically falls back to TF-IDF lexical search over `content` in
     that case, so RAG still works without any AI credentials.

Safe to re-run: existing chunks for a given (source_table, source_id) are
replaced rather than duplicated.

Usage (from repo root, with the backend venv active):
    DATABASE_URL=sqlite:///./backend/dev.db python ai/ingestion/ingest_documents.py
"""
import sys
import textwrap
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.models.ai import DocumentChunk  # noqa: E402
from app.models.legal import LegalResource  # noqa: E402
from app.models.temple import Temple  # noqa: E402
from app.services.ai.factory import get_embedding_provider  # noqa: E402

CHUNK_SIZE_CHARS = 800


def _chunk_text(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []
    return textwrap.wrap(text, CHUNK_SIZE_CHARS, break_long_words=False, break_on_hyphens=False) or [text]


def _replace_chunks(db, source_table: str, source_id, source_title: str, source_url: str | None, text: str):
    db.query(DocumentChunk).filter(
        DocumentChunk.source_table == source_table, DocumentChunk.source_id == source_id
    ).delete()

    pieces = _chunk_text(text)
    rows = [
        DocumentChunk(
            source_table=source_table,
            source_id=source_id,
            source_title=source_title,
            source_url=source_url,
            chunk_index=i,
            content=piece,
        )
        for i, piece in enumerate(pieces)
    ]
    db.add_all(rows)
    return rows


def ingest_legal_resources(db) -> list[DocumentChunk]:
    all_new_rows = []
    for resource in db.query(LegalResource).all():
        text = f"{resource.title}. {resource.short_explanation}"
        rows = _replace_chunks(
            db, "legal_resources", resource.id, resource.title, resource.original_url, text
        )
        all_new_rows.extend(rows)
    return all_new_rows


def ingest_temples(db) -> list[DocumentChunk]:
    all_new_rows = []
    for temple in db.query(Temple).filter(Temple.deleted_at.is_(None)).all():
        parts = [
            f"{temple.name}, {temple.district}, {temple.state}.",
            temple.historical_background or "",
            temple.architecture_details or "",
        ]
        text = " ".join(p for p in parts if p).strip()
        if not text:
            continue
        source_url = temple.official_website
        rows = _replace_chunks(db, "temples", temple.id, temple.name, source_url, text)
        all_new_rows.extend(rows)
    return all_new_rows


def embed_chunks(db, rows: list[DocumentChunk], settings) -> int:
    provider = get_embedding_provider(settings)
    if provider is None:
        print(
            "No embedding provider configured (EMBEDDING_PROVIDER/GEMINI_API_KEY not set) — "
            "chunks are indexed for lexical (TF-IDF) search only. RAG retrieval still works; "
            "see docs/AI_RAG_GUIDE.md to enable semantic search."
        )
        return 0

    from datetime import datetime, timezone

    embedded = 0
    batch_size = 20
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        vectors = provider.embed([r.content for r in batch])
        for row, vector in zip(batch, vectors):
            row.embedding = vector
            row.embedding_model = settings.embedding_model
            row.embedded_at = datetime.now(timezone.utc)
            embedded += 1
    return embedded


def main() -> int:
    settings = get_settings()
    db = SessionLocal()
    try:
        new_rows = []
        new_rows.extend(ingest_legal_resources(db))
        db.flush()
        new_rows.extend(ingest_temples(db))
        db.flush()

        embedded_count = embed_chunks(db, new_rows, settings)
        db.commit()

        print(f"Indexed {len(new_rows)} chunks ({embedded_count} embedded).")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
