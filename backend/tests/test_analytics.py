from app.models.enums import HeritageCategory, UserRole, VerificationStatus
from app.models.temple import Temple
from app.models.user import User


def _register_and_login(client, email="user@example.com", password="Str0ngPass!23"):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Test User",
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return login.json()["access_token"]


def test_analytics_requires_auth(client):
    resp = client.get("/api/v1/analytics/overview")
    assert resp.status_code == 401


def test_analytics_rejects_plain_registered_user(client):
    token = _register_and_login(client)
    resp = client.get("/api/v1/analytics/overview", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


def test_analytics_overview_reflects_real_data(client, db_session):
    admin_token = _register_and_login(client, "admin@example.com")
    admin_user = db_session.query(User).filter(User.email == "admin@example.com").first()
    admin_user.role = UserRole.ADMINISTRATOR
    db_session.commit()

    db_session.add(
        Temple(
            name="Test Temple",
            slug="test-temple",
            state="Tamil Nadu",
            district="Thanjavur",
            heritage_category=HeritageCategory.ANCIENT_TEMPLE,
            verification_status=VerificationStatus.VERIFIED,
        )
    )
    db_session.commit()

    resp = client.get("/api/v1/analytics/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    body = resp.json()

    assert body["temples"]["total"] == 1
    assert any(item["label"] == "verified" and item["count"] == 1 for item in body["temples"]["by_verification_status"])
    assert any(item["label"] == "Tamil Nadu" for item in body["temples"]["by_state"])
    # No report data yet — must be an honest zero, never fabricated.
    assert body["reports"]["total"] == 0
    assert body["reports"]["submissions_by_month"] == []
    assert "generated_at" in body
    assert isinstance(body["ml_models"], list)


def test_researcher_role_can_view_analytics(client, db_session):
    token = _register_and_login(client, "researcher@example.com")
    user = db_session.query(User).filter(User.email == "researcher@example.com").first()
    user.role = UserRole.RESEARCHER
    db_session.commit()

    resp = client.get("/api/v1/analytics/overview", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
