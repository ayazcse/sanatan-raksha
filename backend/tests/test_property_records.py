def _login(client, email="property@example.com"):
    client.post("/api/v1/auth/register", json={"email": email, "password": "Str0ngPass!23", "full_name": "Property User", "accept_terms": True, "accept_privacy_policy": True})
    return client.post("/api/v1/auth/login", json={"email": email, "password": "Str0ngPass!23"}).json()["access_token"]

def _payload(**overrides):
    data = {"title": "Official land record reference", "description": "Index entry for a cited public record.", "record_type": "verified_official_record", "case_reference_number": "REF-2026-01", "court_or_authority_name": "District Records Office", "source_url": "https://example.gov.in/record"}
    data.update(overrides)
    return data

def test_property_record_submission_requires_login(client):
    assert client.post("/api/v1/property-records", json=_payload()).status_code == 401

def test_property_record_submission_is_private_until_verified(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/v1/property-records", json=_payload(), headers=headers)
    assert created.status_code == 201
    assert created.json()["verification_status"] == "pending_review"
    public = client.get("/api/v1/property-records")
    assert public.status_code == 200
    assert public.json()["total"] == 0
    mine = client.get("/api/v1/property-records/mine", headers=headers)
    assert mine.status_code == 200 and len(mine.json()) == 1

def test_property_record_moderation_is_role_gated(client, db_session):
    from app.models.enums import UserRole, VerificationStatus
    from app.models.user import User
    token = _login(client, "propertymod@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/v1/property-records", json=_payload(), headers=headers).json()
    user = db_session.query(User).filter(User.email == "propertymod@example.com").first()
    user.role = UserRole.MODERATOR
    db_session.commit()
    response = client.patch(f"/api/v1/property-records/{created['id']}/verification-status", json={"verification_status": "verified", "note": "Checked against source"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["verification_status"] == "verified"
    assert client.get("/api/v1/property-records").json()["total"] == 1
