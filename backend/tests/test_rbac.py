from app.models.enums import UserRole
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


def test_registration_ignores_client_supplied_role(client, db_session):
    """A role field smuggled into the registration payload must never be honoured."""
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "sneaky@example.com",
            "password": "Str0ngPass!23",
            "full_name": "Sneaky User",
            "accept_terms": True,
            "accept_privacy_policy": True,
            "role": "administrator",  # not a declared field on UserRegister — must be ignored
        },
    )
    assert resp.status_code == 201
    assert resp.json()["role"] == "registered_user"


def test_non_admin_cannot_change_roles(client):
    token = _register_and_login(client, "plain@example.com")
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    resp = client.patch(
        f"/api/v1/admin/users/{me['id']}/role",
        json={"role": "administrator"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


def test_admin_can_change_roles(client, db_session):
    admin_token = _register_and_login(client, "admin@example.com")
    target_token = _register_and_login(client, "target@example.com")

    # Promote the first user to admin directly in the DB — simulating an
    # already-provisioned administrator (see scripts/create_admin.py for the
    # real bootstrap path).
    admin_user = db_session.query(User).filter(User.email == "admin@example.com").first()
    admin_user.role = UserRole.ADMINISTRATOR
    db_session.commit()

    target_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {target_token}"}).json()

    resp = client.patch(
        f"/api/v1/admin/users/{target_me['id']}/role",
        json={"role": "moderator"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "moderator"


def test_role_change_is_audited(client, db_session):
    from app.models.audit import AuditLog

    admin_token = _register_and_login(client, "admin2@example.com")
    target_token = _register_and_login(client, "target2@example.com")

    admin_user = db_session.query(User).filter(User.email == "admin2@example.com").first()
    admin_user.role = UserRole.ADMINISTRATOR
    db_session.commit()

    target_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {target_token}"}).json()
    client.patch(
        f"/api/v1/admin/users/{target_me['id']}/role",
        json={"role": "researcher"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    entries = db_session.query(AuditLog).filter(AuditLog.action == "user_role_updated").all()
    assert len(entries) == 1
    assert entries[0].target_id == target_me["id"]


def test_deactivated_account_is_rejected(client, db_session):
    from datetime import datetime, timezone

    token = _register_and_login(client, "deactivated@example.com")
    user = db_session.query(User).filter(User.email == "deactivated@example.com").first()
    user.deactivated_at = datetime.now(timezone.utc)
    user.is_active = False
    db_session.commit()

    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403
