def _moderator_token(client, db_session, email="legalmod@example.com"):
    from app.models.enums import UserRole
    from app.models.user import User

    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Str0ngPass!23",
            "full_name": "Legal Moderator",
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Str0ngPass!23"})
    token = login.json()["access_token"]

    user = db_session.query(User).filter(User.email == email).first()
    user.role = UserRole.MODERATOR
    db_session.commit()
    return token


def _resource_payload(**overrides):
    payload = {
        "title": "Right to Freedom of Religion — Article 25",
        "category": "constitutional_provision",
        "source_organisation": "India Code",
        "original_url": "https://www.indiacode.nic.in/handle/123456789/1362",
        "short_explanation": "Guarantees freedom of conscience and free profession, practice and propagation of religion, subject to public order, morality and health.",
        "jurisdiction": "India",
    }
    payload.update(overrides)
    return payload


def test_create_legal_resource_requires_moderator(client):
    resp = client.post("/api/v1/legal/resources", json=_resource_payload())
    assert resp.status_code == 401


def test_moderator_can_create_and_public_can_read(client, db_session):
    token = _moderator_token(client, db_session)
    resp = client.post(
        "/api/v1/legal/resources",
        json=_resource_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["verification_status"] == "verified"
    assert body["last_verified_date"] is not None

    public = client.get("/api/v1/legal/resources")
    assert public.status_code == 200
    assert public.json()["total"] == 1


def test_filter_by_category(client, db_session):
    token = _moderator_token(client, db_session)
    headers = {"Authorization": f"Bearer {token}"}
    client.post("/api/v1/legal/resources", json=_resource_payload(), headers=headers)
    client.post(
        "/api/v1/legal/resources",
        json=_resource_payload(
            title="Places of Worship (Special Provisions) Act, 1991",
            category="central_law",
            original_url="https://www.indiacode.nic.in/handle/123456789/1992",
        ),
        headers=headers,
    )

    resp = client.get("/api/v1/legal/resources", params={"category": "central_law"})
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["category"] == "central_law"


def test_list_categories(client, db_session):
    token = _moderator_token(client, db_session)
    client.post(
        "/api/v1/legal/resources",
        json=_resource_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )
    resp = client.get("/api/v1/legal/categories")
    assert resp.status_code == 200
    assert "constitutional_provision" in resp.json()
