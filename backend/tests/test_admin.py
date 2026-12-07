import uuid

from app.models.enums import UserRole
from app.models.user import DataDeletionRequest, User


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


def _make_admin(client, db_session, email="admin@example.com"):
    token = _register_and_login(client, email)
    user = db_session.query(User).filter(User.email == email).first()
    user.role = UserRole.ADMINISTRATOR
    db_session.commit()
    return token


def test_list_users_requires_admin(client):
    token = _register_and_login(client)
    resp = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


def test_admin_can_list_and_filter_users(client, db_session):
    admin_token = _make_admin(client, db_session)
    _register_and_login(client, "second@example.com")

    resp = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    emails = {u["email"] for u in resp.json()}
    assert {"admin@example.com", "second@example.com"} <= emails

    resp = client.get(
        "/api/v1/admin/users", params={"q": "second"}, headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert [u["email"] for u in resp.json()] == ["second@example.com"]


def test_admin_cannot_deactivate_self(client, db_session):
    admin_token = _make_admin(client, db_session)
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_token}"}).json()

    resp = client.patch(
        f"/api/v1/admin/users/{me['id']}/deactivate", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 400


def test_admin_can_deactivate_other_user(client, db_session):
    admin_token = _make_admin(client, db_session)
    target_token = _register_and_login(client, "target@example.com")
    target_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {target_token}"}).json()

    resp = client.patch(
        f"/api/v1/admin/users/{target_me['id']}/deactivate", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False

    # Deactivated user can no longer authenticate for privileged endpoints.
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {target_token}"})
    assert resp.status_code == 403


def test_deletion_request_workflow(client, db_session):
    user_token = _register_and_login(client, "deleteme@example.com")
    resp = client.post(
        "/api/v1/users/me/deletion-request",
        json={"reason": "No longer wish to use the platform."},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert resp.status_code == 201

    admin_token = _make_admin(client, db_session)
    resp = client.get("/api/v1/admin/deletion-requests", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 1
    assert items[0]["user_email"] == "deleteme@example.com"

    request_id = items[0]["id"]
    resp = client.patch(
        f"/api/v1/admin/deletion-requests/{request_id}",
        params={"new_status": "processed"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200

    db_session.expire_all()
    req = db_session.get(DataDeletionRequest, uuid.UUID(request_id))
    assert req.status == "processed"
    assert req.processed_by_admin_id is not None


def test_audit_log_lists_privileged_actions(client, db_session):
    admin_token = _make_admin(client, db_session)
    target_token = _register_and_login(client, "target2@example.com")
    target_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {target_token}"}).json()

    client.patch(
        f"/api/v1/admin/users/{target_me['id']}/role",
        json={"role": "moderator"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    resp = client.get("/api/v1/admin/audit-log", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert any(item["action"] == "user_role_updated" for item in body["items"])


def test_ml_models_endpoint_empty_before_training(client, db_session):
    admin_token = _make_admin(client, db_session)
    resp = client.get("/api/v1/admin/ml-models", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert resp.json() == []
