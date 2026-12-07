"""
Tests for Dharma AI. No real GEMINI_API_KEY/OpenAI credentials are available
in this test environment (by design — see docs/KNOWN_LIMITATIONS.md), so
these tests verify:
  1. The "not configured" path is honest and clear (503, not a fake reply).
  2. Conversation CRUD and access control work correctly.
  3. The retriever's lexical (TF-IDF) fallback mode genuinely retrieves and
     ranks real content — this part needs no AI credentials to test.

Live generation against a real Gemini/OpenAI-compatible endpoint is outside
what can be verified here; the provider code is written and reviewed against
the installed SDKs' real method signatures (see services/ai/gemini_provider.py
and services/ai/openai_compatible_provider.py) but not live-called.
"""
import os


def test_ai_status_reports_not_configured_by_default(client):
    resp = client.get("/api/v1/ai/status")
    assert resp.status_code == 200
    assert resp.json()["configured"] is False
    assert resp.json()["provider"] is None


def test_create_conversation_anonymous(client):
    resp = client.post("/api/v1/ai/conversations", json={"language": "en"})
    assert resp.status_code == 201
    assert resp.json()["language"] == "en"


def test_sending_message_without_configured_provider_returns_503_not_fake_reply(client):
    conv = client.post("/api/v1/ai/conversations", json={"language": "en"}).json()
    resp = client.post(
        f"/api/v1/ai/conversations/{conv['id']}/messages",
        json={"content": "Tell me about Brihadeeswarar Temple"},
    )
    assert resp.status_code == 503
    assert "not configured" in resp.json()["detail"].lower()


def test_cannot_message_nonexistent_conversation(client):
    import uuid

    resp = client.post(
        f"/api/v1/ai/conversations/{uuid.uuid4()}/messages", json={"content": "Hello"}
    )
    assert resp.status_code == 404


def test_owned_conversation_requires_owner_to_view(client):
    token_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "aiuser@example.com",
            "password": "Str0ngPass!23",
            "full_name": "AI User",
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    login = client.post(
        "/api/v1/auth/login", json={"email": "aiuser@example.com", "password": "Str0ngPass!23"}
    )
    token = login.json()["access_token"]

    conv = client.post(
        "/api/v1/ai/conversations",
        json={"language": "en"},
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # A stranger cannot view someone else's owned conversation
    stranger = client.post(
        "/api/v1/auth/register",
        json={
            "email": "stranger_ai@example.com",
            "password": "Str0ngPass!23",
            "full_name": "Stranger",
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    stranger_login = client.post(
        "/api/v1/auth/login", json={"email": "stranger_ai@example.com", "password": "Str0ngPass!23"}
    )
    stranger_token = stranger_login.json()["access_token"]

    resp = client.get(
        f"/api/v1/ai/conversations/{conv['id']}",
        headers={"Authorization": f"Bearer {stranger_token}"},
    )
    assert resp.status_code == 403

    # Owner can view it
    owner_resp = client.get(
        f"/api/v1/ai/conversations/{conv['id']}", headers={"Authorization": f"Bearer {token}"}
    )
    assert owner_resp.status_code == 200


def test_retriever_lexical_fallback_ranks_relevant_chunk_first(db_session):
    """
    With no embedding provider configured (the default in this test
    environment), the retriever must fall back to real TF-IDF lexical
    search rather than returning nothing or random results.
    """
    from app.models.ai import DocumentChunk
    from app.services.ai.retriever import retrieve

    db_session.add(
        DocumentChunk(
            source_table="legal_resources",
            source_id="00000000-0000-0000-0000-000000000001",
            source_title="Places of Worship Act",
            source_url="https://example.gov/pow-act",
            chunk_index=0,
            content="The Places of Worship Act maintains the religious character of a site as it stood in 1947.",
        )
    )
    db_session.add(
        DocumentChunk(
            source_table="temples",
            source_id="00000000-0000-0000-0000-000000000002",
            source_title="Konark Sun Temple",
            source_url="https://whc.unesco.org/en/list/246/",
            chunk_index=0,
            content="Konark Sun Temple is a 13th century stone chariot dedicated to the sun god Surya.",
        )
    )
    db_session.commit()

    results = retrieve(db_session, "What does the Places of Worship Act say?", embedding_provider=None, top_k=5)
    assert len(results) > 0
    assert results[0].source_title == "Places of Worship Act"


def test_retriever_returns_empty_when_no_chunks_exist(db_session):
    from app.services.ai.retriever import retrieve

    results = retrieve(db_session, "anything", embedding_provider=None, top_k=5)
    assert results == []


def test_factory_returns_none_when_unconfigured():
    from app.core.config import Settings
    from app.services.ai.factory import get_embedding_provider, get_llm_provider

    settings = Settings(ai_provider="none", embedding_provider="none", jwt_secret_key="x")
    assert get_llm_provider(settings) is None
    assert get_embedding_provider(settings) is None


def test_factory_returns_none_when_gemini_selected_but_no_key():
    from app.core.config import Settings
    from app.services.ai.factory import get_llm_provider

    settings = Settings(ai_provider="gemini", gemini_api_key=None, jwt_secret_key="x")
    assert get_llm_provider(settings) is None
