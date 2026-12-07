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


def test_update_profile(client):
    token = _register_and_login(client)
    resp = client.patch(
        "/api/v1/users/me",
        json={"full_name": "Updated Name"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Updated Name"


def test_record_consent(client, db_session):
    from app.models.user import UserConsent

    token = _register_and_login(client)
    resp = client.post(
        "/api/v1/users/me/consents",
        json={"consent_type": "data_use_for_model_training", "granted": False, "policy_version": "1.0"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    rows = db_session.query(UserConsent).all()
    assert len(rows) == 1
    assert rows[0].granted is False


def test_account_deletion_request_is_pending_not_immediate(client, db_session):
    from app.models.user import DataDeletionRequest

    token = _register_and_login(client)
    resp = client.post(
        "/api/v1/users/me/deletion-request",
        json={"reason": "No longer wish to use the platform"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201

    row = db_session.query(DataDeletionRequest).first()
    assert row.status == "pending"

    # account must still exist and be usable until the request is processed
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
