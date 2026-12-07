import os

# Must happen before any `app.*` import pulls in app.core.config, since
# Settings() reads the environment once (and is cached via lru_cache).
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("APP_ENV", "development")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
import app.models  # noqa: E402,F401  (registers all tables on Base.metadata)
from app.main import app  # noqa: E402  (must be imported last: binds `app` to the FastAPI instance)
from app.core.rate_limit import limiter  # noqa: E402

# The auth endpoints' per-IP rate limiting (app/api/v1/auth.py, see
# docs/SECURITY.md) keys on the client's remote address, which is a single
# fixed value ("testclient") for every request made through FastAPI's
# TestClient. Left enabled, running the full test suite would itself trip
# the limiter partway through (real failure observed during development:
# dozens of unrelated tests failed with "429 Too Many Requests" once this
# limiter was added). Rate limiting is therefore disabled by default for
# the test suite as a whole; tests/test_rate_limiting.py re-enables it
# specifically, in an isolated fixture, to verify the limiter itself works.
limiter.enabled = False

test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function", autouse=True)
def _fresh_schema():
    """Recreate all tables before every test so tests are isolated."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


def _override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def db_session():
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()
