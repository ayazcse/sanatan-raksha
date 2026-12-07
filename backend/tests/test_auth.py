def _register_payload(**overrides):
    payload = {
        "email": "devotee@example.com",
        "password": "Str0ngPass!23",
        "full_name": "Test Devotee",
        "phone_number": "+919999999999",
        "accept_terms": True,
        "accept_privacy_policy": True,
    }
    payload.update(overrides)
    return payload


def test_register_success(client):
    resp = client.post("/api/v1/auth/register", json=_register_payload())
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "devotee@example.com"
    assert body["role"] == "registered_user"
    assert "hashed_password" not in body  # never leak the hash


def test_register_rejects_weak_password(client):
    resp = client.post("/api/v1/auth/register", json=_register_payload(password="11111111111"))
    assert resp.status_code == 422


def test_register_requires_terms_acceptance(client):
    resp = client.post("/api/v1/auth/register", json=_register_payload(accept_terms=False))
    assert resp.status_code == 422


def test_register_duplicate_email_rejected(client):
    client.post("/api/v1/auth/register", json=_register_payload())
    resp = client.post("/api/v1/auth/register", json=_register_payload())
    assert resp.status_code == 409


def test_login_success_issues_tokens(client):
    client.post("/api/v1/auth/register", json=_register_payload())
    resp = client.post(
        "/api/v1/auth/login", json={"email": "devotee@example.com", "password": "Str0ngPass!23"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


def test_login_wrong_password_rejected(client):
    client.post("/api/v1/auth/register", json=_register_payload())
    resp = client.post(
        "/api/v1/auth/login", json={"email": "devotee@example.com", "password": "WrongPassword123"}
    )
    assert resp.status_code == 401


def test_login_nonexistent_user_rejected(client):
    resp = client.post(
        "/api/v1/auth/login", json={"email": "nobody@example.com", "password": "WhateverPass123"}
    )
    assert resp.status_code == 401


def test_me_requires_authentication(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_me_returns_current_user(client):
    client.post("/api/v1/auth/register", json=_register_payload())
    login = client.post(
        "/api/v1/auth/login", json={"email": "devotee@example.com", "password": "Str0ngPass!23"}
    )
    token = login.json()["access_token"]
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "devotee@example.com"


def test_refresh_token_issues_new_access_token(client):
    client.post("/api/v1/auth/register", json=_register_payload())
    login = client.post(
        "/api/v1/auth/login", json={"email": "devotee@example.com", "password": "Str0ngPass!23"}
    )
    refresh_token = login.json()["refresh_token"]
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_access_token_cannot_be_used_as_refresh_token(client):
    client.post("/api/v1/auth/register", json=_register_payload())
    login = client.post(
        "/api/v1/auth/login", json={"email": "devotee@example.com", "password": "Str0ngPass!23"}
    )
    access_token = login.json()["access_token"]
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert resp.status_code == 401


def test_forgot_password_does_not_leak_account_existence(client):
    client.post("/api/v1/auth/register", json=_register_payload())
    resp_existing = client.post("/api/v1/auth/forgot-password", json={"email": "devotee@example.com"})
    resp_missing = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert resp_existing.status_code == 200
    assert resp_missing.status_code == 200
    assert resp_existing.json() == resp_missing.json()


def test_password_reset_flow(client, db_session):
    from app.services import auth_service

    client.post("/api/v1/auth/register", json=_register_payload())
    token = auth_service.start_password_reset(db_session, "devotee@example.com")
    assert token is not None

    resp = client.post("/api/v1/auth/reset-password", json={"token": token, "new_password": "NewStr0ngPass!99"})
    assert resp.status_code == 200

    # old password no longer works
    old_login = client.post(
        "/api/v1/auth/login", json={"email": "devotee@example.com", "password": "Str0ngPass!23"}
    )
    assert old_login.status_code == 401

    # new password works
    new_login = client.post(
        "/api/v1/auth/login", json={"email": "devotee@example.com", "password": "NewStr0ngPass!99"}
    )
    assert new_login.status_code == 200
