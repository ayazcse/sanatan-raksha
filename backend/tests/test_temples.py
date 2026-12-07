def _register_and_login(client, email="temple@example.com", password="Str0ngPass!23"):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Temple User",
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return login.json()["access_token"]


def _temple_payload(**overrides):
    payload = {
        "name": "Brihadeeswarar Temple",
        "state": "Tamil Nadu",
        "district": "Thanjavur",
        "heritage_category": "ancient_temple",
        "historical_period": "Chola dynasty, 11th century CE",
        "sources": [
            {
                "source_name": "UNESCO World Heritage List",
                "source_url": "https://whc.unesco.org/en/list/250",
            }
        ],
    }
    payload.update(overrides)
    return payload


def test_create_temple_requires_auth(client):
    resp = client.post("/api/v1/temples", json=_temple_payload())
    assert resp.status_code == 401


def test_create_temple_defaults_to_unverified(client):
    token = _register_and_login(client)
    resp = client.post(
        "/api/v1/temples", json=_temple_payload(), headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["verification_status"] == "unverified"
    assert body["slug"] == "brihadeeswarar-temple"
    assert len(body["sources"]) == 1


def test_list_temples_filters_by_state(client):
    token = _register_and_login(client)
    client.post(
        "/api/v1/temples", json=_temple_payload(), headers={"Authorization": f"Bearer {token}"}
    )
    client.post(
        "/api/v1/temples",
        json=_temple_payload(name="Meenakshi Amman Temple", state="Tamil Nadu", district="Madurai"),
        headers={"Authorization": f"Bearer {token}"},
    )
    client.post(
        "/api/v1/temples",
        json=_temple_payload(name="Konark Sun Temple", state="Odisha", district="Puri"),
        headers={"Authorization": f"Bearer {token}"},
    )

    resp = client.get("/api/v1/temples", params={"state": "Tamil Nadu"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert all(t["state"] == "Tamil Nadu" for t in body["items"])


def test_duplicate_slug_gets_suffix(client):
    token = _register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    r1 = client.post("/api/v1/temples", json=_temple_payload(), headers=headers)
    r2 = client.post("/api/v1/temples", json=_temple_payload(), headers=headers)
    assert r1.json()["slug"] == "brihadeeswarar-temple"
    assert r2.json()["slug"] == "brihadeeswarar-temple-2"


def test_non_moderator_cannot_verify_temple(client):
    token = _register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/v1/temples", json=_temple_payload(), headers=headers).json()

    resp = client.patch(
        f"/api/v1/temples/{created['id']}/verification-status",
        json={"verification_status": "verified"},
        headers=headers,
    )
    assert resp.status_code == 403


def test_moderator_can_verify_temple_and_it_counts_in_public_stats(client, db_session):
    from app.models.enums import UserRole
    from app.models.user import User

    token = _register_and_login(client, "mod_owner@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/v1/temples", json=_temple_payload(), headers=headers).json()

    user = db_session.query(User).filter(User.email == "mod_owner@example.com").first()
    user.role = UserRole.MODERATOR
    db_session.commit()

    resp = client.patch(
        f"/api/v1/temples/{created['id']}/verification-status",
        json={"verification_status": "verified", "note": "Checked against UNESCO listing"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["verification_status"] == "verified"

    stats = client.get("/api/v1/public/stats").json()
    assert stats["verified_temples"] == 1


def test_get_temple_not_found(client):
    import uuid

    resp = client.get(f"/api/v1/temples/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_list_my_temples(client, db_session):
    token = _register_and_login(client, "mytemples@example.com")
    resp = client.post(
        "/api/v1/temples", json=_temple_payload(), headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 201

    other_token = _register_and_login(client, "other@example.com")
    client.post(
        "/api/v1/temples",
        json=_temple_payload(name="Someone Else's Temple"),
        headers={"Authorization": f"Bearer {other_token}"},
    )

    resp = client.get("/api/v1/temples/mine", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    names = [t["name"] for t in resp.json()]
    assert names == ["Brihadeeswarar Temple"]


def test_verification_queue_requires_moderator(client):
    token = _register_and_login(client, "plain2@example.com")
    resp = client.get("/api/v1/temples/verification-queue", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


def test_verification_queue_lists_unverified_temples(client, db_session):
    from app.models.enums import UserRole
    from app.models.user import User

    user_token = _register_and_login(client, "submitter@example.com")
    client.post(
        "/api/v1/temples", json=_temple_payload(), headers={"Authorization": f"Bearer {user_token}"}
    )

    mod_token = _register_and_login(client, "modq@example.com")
    mod = db_session.query(User).filter(User.email == "modq@example.com").first()
    mod.role = UserRole.MODERATOR
    db_session.commit()

    resp = client.get("/api/v1/temples/verification-queue", headers={"Authorization": f"Bearer {mod_token}"})
    assert resp.status_code == 200
    assert any(t["name"] == "Brihadeeswarar Temple" for t in resp.json())
