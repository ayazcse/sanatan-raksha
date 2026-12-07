def _login(client, email="heritage@example.com"):
    client.post("/api/v1/auth/register", json={"email": email, "password": "Str0ngPass!23", "full_name": "Heritage User", "accept_terms": True, "accept_privacy_policy": True})
    return client.post("/api/v1/auth/login", json={"email": email, "password": "Str0ngPass!23"}).json()["access_token"]

def _payload(**overrides):
    data = {"title": "Public inscription catalogue entry", "document_type": "inscription", "language": "Sanskrit", "source_url": "https://example.org/inscription", "source_attribution": "Public archive catalogue", "license": "public_domain", "copyright_notes": "Source states public domain"}
    data.update(overrides)
    return data

def test_heritage_submission_requires_login(client):
    assert client.post("/api/v1/heritage/documents", json=_payload()).status_code == 401

def test_heritage_requires_https_public_source_and_no_direct_upload(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/v1/heritage/documents", json=_payload(source_url="http://example.org/file"), headers=headers)
    assert response.status_code == 422
    response = client.post("/api/v1/heritage/documents", json=_payload(), headers=headers)
    assert response.status_code == 201
    assert response.json()["verification_status"] == "pending_review"
    assert response.json()["source_url"] == "https://example.org/inscription"
    assert client.get("/api/v1/heritage/documents").json()["total"] == 0

def test_heritage_archive_publishes_only_after_moderation(client, db_session):
    from app.models.enums import UserRole
    from app.models.user import User
    token = _login(client, "heritagemod@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/v1/heritage/documents", json=_payload(), headers=headers).json()
    user = db_session.query(User).filter(User.email == "heritagemod@example.com").first()
    user.role = UserRole.MODERATOR
    db_session.commit()
    response = client.patch(f"/api/v1/heritage/documents/{created['id']}/verification-status", json={"verification_status": "verified", "note": "Source and licence checked"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["verification_status"] == "verified"
    assert client.get("/api/v1/heritage/documents").json()["total"] == 1
