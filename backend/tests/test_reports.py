def _register_and_login(client, email="reporter@example.com", password="Str0ngPass!23"):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Reporter",
            "accept_terms": True,
            "accept_privacy_policy": True,
        },
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return login.json()["access_token"]


def _moderator_token(client, db_session, email="reportmod@example.com"):
    from app.models.enums import UserRole
    from app.models.user import User

    token = _register_and_login(client, email)
    user = db_session.query(User).filter(User.email == email).first()
    user.role = UserRole.MODERATOR
    db_session.commit()
    return token


def _report_payload(**overrides):
    payload = {
        "category": "damage_to_heritage_structure",
        "approximate_location": "Near the eastern gopuram",
        "description": "A section of the outer compound wall appears to have been damaged overnight.",
        "is_anonymous": False,
        "reporter_consent_given": True,
    }
    payload.update(overrides)
    return payload


def test_schema_has_no_identity_group_field():
    """
    Structural safeguard check: the incident report creation schema must
    never grow a field for an alleged perpetrator's religion, caste,
    ethnicity or community, however it might be named.
    """
    from app.schemas.report import IncidentReportCreate

    field_names = set(IncidentReportCreate.model_fields.keys())
    forbidden_substrings = ["religio", "caste", "ethnic", "community_of", "perpetrator"]
    for field in field_names:
        for bad in forbidden_substrings:
            assert bad not in field.lower(), f"Forbidden field detected: {field}"


def test_anonymous_submission_does_not_require_auth(client):
    resp = client.post("/api/v1/reports", json=_report_payload(is_anonymous=True))
    assert resp.status_code == 201
    assert resp.json()["status"] == "submitted"


def test_non_anonymous_submission_requires_auth(client):
    resp = client.post("/api/v1/reports", json=_report_payload(is_anonymous=False))
    assert resp.status_code == 401


def test_authenticated_non_anonymous_submission_succeeds(client):
    token = _register_and_login(client)
    resp = client.post(
        "/api/v1/reports",
        json=_report_payload(is_anonymous=False),
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201


def test_consent_is_required(client):
    resp = client.post(
        "/api/v1/reports", json=_report_payload(is_anonymous=True, reporter_consent_given=False)
    )
    assert resp.status_code == 422


def test_submitted_report_is_never_public(client, db_session):
    from app.models.report import IncidentReport

    client.post("/api/v1/reports", json=_report_payload(is_anonymous=True))
    report = db_session.query(IncidentReport).first()
    assert report.is_public is False
    assert report.status.value == "submitted"


def test_public_listing_excludes_unmoderated_reports(client):
    client.post("/api/v1/reports", json=_report_payload(is_anonymous=True))
    resp = client.get("/api/v1/reports")
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


def test_public_listing_response_omits_description_and_reporter_fields(client, db_session):
    """Even once public, the public schema must never leak description/evidence/reporter info."""
    token = _moderator_token(client, db_session)
    submit = client.post("/api/v1/reports", json=_report_payload(is_anonymous=True))
    report_id = submit.json()["id"]

    client.patch(
        f"/api/v1/reports/{report_id}/status",
        json={"new_status": "resolved", "make_public": True, "notes": "Confirmed and repaired"},
        headers={"Authorization": f"Bearer {token}"},
    )

    resp = client.get("/api/v1/reports")
    body = resp.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert "description" not in item
    assert "reporter_user_id" not in item
    assert "evidence" not in item


def test_non_moderator_cannot_update_status(client):
    token = _register_and_login(client)
    submit = client.post(
        "/api/v1/reports",
        json=_report_payload(is_anonymous=False),
        headers={"Authorization": f"Bearer {token}"},
    )
    report_id = submit.json()["id"]

    resp = client.patch(
        f"/api/v1/reports/{report_id}/status",
        json={"new_status": "verified", "make_public": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


def test_moderator_can_mark_duplicate(client, db_session):
    token = _moderator_token(client, db_session)
    r1 = client.post("/api/v1/reports", json=_report_payload(is_anonymous=True)).json()
    r2 = client.post("/api/v1/reports", json=_report_payload(is_anonymous=True)).json()

    resp = client.patch(
        f"/api/v1/reports/{r2['id']}/status",
        json={"new_status": "duplicate", "duplicate_of_report_id": r1["id"]},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "duplicate"


def test_duplicate_without_reference_rejected(client, db_session):
    token = _moderator_token(client, db_session)
    r1 = client.post("/api/v1/reports", json=_report_payload(is_anonymous=True)).json()

    resp = client.patch(
        f"/api/v1/reports/{r1['id']}/status",
        json={"new_status": "duplicate"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 400


def test_rejected_status_without_make_public_stays_private(client, db_session):
    token = _moderator_token(client, db_session)
    r1 = client.post("/api/v1/reports", json=_report_payload(is_anonymous=True)).json()

    client.patch(
        f"/api/v1/reports/{r1['id']}/status",
        json={"new_status": "rejected", "make_public": False},
        headers={"Authorization": f"Bearer {token}"},
    )
    resp = client.get("/api/v1/reports")
    assert resp.json()["total"] == 0


def test_moderation_queue_visible_to_moderators_only(client, db_session):
    client.post("/api/v1/reports", json=_report_payload(is_anonymous=True))
    reporter_token = _register_and_login(client, "plainuser2@example.com")

    forbidden = client.get(
        "/api/v1/reports/moderation-queue", headers={"Authorization": f"Bearer {reporter_token}"}
    )
    assert forbidden.status_code == 403

    mod_token = _moderator_token(client, db_session, "qmod@example.com")
    allowed = client.get(
        "/api/v1/reports/moderation-queue", headers={"Authorization": f"Bearer {mod_token}"}
    )
    assert allowed.status_code == 200
    assert len(allowed.json()) == 1


def test_owner_can_view_own_report_detail(client):
    token = _register_and_login(client, "owner@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    submit = client.post("/api/v1/reports", json=_report_payload(is_anonymous=False), headers=headers)
    report_id = submit.json()["id"]

    resp = client.get(f"/api/v1/reports/{report_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["description"]


def test_non_owner_non_moderator_cannot_view_report_detail(client):
    owner_token = _register_and_login(client, "owner2@example.com")
    submit = client.post(
        "/api/v1/reports",
        json=_report_payload(is_anonymous=False),
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    report_id = submit.json()["id"]

    stranger_token = _register_and_login(client, "stranger@example.com")
    resp = client.get(f"/api/v1/reports/{report_id}", headers={"Authorization": f"Bearer {stranger_token}"})
    assert resp.status_code == 403
