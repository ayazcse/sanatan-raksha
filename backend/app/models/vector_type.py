"""
Portable vector column type.

On PostgreSQL, uses the real `pgvector` column type (enables ANN search via
`<->` operators once the `vector` extension is installed — see
database/migrations and docs/AI_RAG_GUIDE.md). On SQLite (local dev/CI where
pgvector isn't available), falls back to a JSON-encoded TEXT column so the
same model code and tests run on both backends; similarity search in that
mode is done in Python (see ai/rag/retriever.py) rather than in the database.
"""
import json

from sqlalchemy.types import TEXT, TypeDecorator


class Vector(TypeDecorator):
    impl = TEXT
    cache_ok = True

    def __init__(self, dim: int, *args, **kwargs):
        self.dim = dim
        super().__init__(*args, **kwargs)

    def __repr__(self) -> str:
        # Explicit, since TypeDecorator's default generic_repr doesn't
        # reliably pick up *args-style constructor params — this is what
        # Alembic autogenerate uses to render the column type in migrations.
        return f"Vector(dim={self.dim})"

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from pgvector.sqlalchemy import Vector as PGVector

            return dialect.type_descriptor(PGVector(self.dim))
        return dialect.type_descriptor(TEXT())

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return json.dumps(list(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value
        return json.loads(value)
