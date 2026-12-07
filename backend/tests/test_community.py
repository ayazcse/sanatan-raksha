def _register_and_login(client, email="orguser@example.com", password="Str0ngPass!23"):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Org User",
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return login.json()["access_token"]


def _org_payload(**overrides):
    payload = {
        "name": "Example Heritage Trust",
        "category": "temple_trust",
        "description": "A community trust supporting temple maintenance.",
        "state": "Karnataka",
        "contact_email": "trust@example.org",
        "contact_publication_consent": False,
    }
    payload.update(overrides)
    return payload


def test_submit_organisation_requires_auth(client):
    resp = client.post("/api/v1/community/organisations", json=_org_payload())
    assert resp.status_code == 401


def test_submit_and_list_organisation(client):
    token = _register_and_login(client)
    resp = client.post(
        "/api/v1/community/organisations",
        json=_org_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["verification_status"] == "pending_review"

    listing = client.get("/api/v1/community/organisations")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1


def test_public_list_never_exposes_contact_fields(client):
    token = _register_and_login(client)
    client.post(
        "/api/v1/community/organisations",
        json=_org_payload(),
        headers={"Authorization": f"Bearer {token}"},
    )
    listing = client.get("/api/v1/community/organisations")
    item = listing.json()["items"][0]
    assert "contact_email" not in item
    assert "contact_phone" not in item


def test_contact_endpoint_requires_consent(client):
    token = _register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(
        "/api/v1/community/organisations",
        json=_org_payload(contact_publication_consent=False),
        headers=headers,
    ).json()

    resp = client.get(f"/api/v1/community/organisations/{created['id']}/contact", headers=headers)
    assert resp.status_code == 403


def test_contact_endpoint_returns_details_when_consented(client):
    token = _register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(
        "/api/v1/community/organisations",
        json=_org_payload(contact_publication_consent=True),
        headers=headers,
    ).json()

    resp = client.get(f"/api/v1/community/organisations/{created['id']}/contact", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["contact_email"] == "trust@example.org"


def test_contact_endpoint_requires_auth(client):
    token = _register_and_login(client)
    created = client.post(
        "/api/v1/community/organisations",
        json=_org_payload(contact_publication_consent=True),
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    resp = client.get(f"/api/v1/community/organisations/{created['id']}/contact")
    assert resp.status_code == 401
