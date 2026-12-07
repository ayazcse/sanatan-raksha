"""
Tests for the moderator-assist duplicate-report detector. Covers the honest
"not configured yet" degradation (no trained/active model) and, once a real
TF-IDF model is trained in-process against the test database, that it
actually finds a near-duplicate pair and ignores an unrelated report.
"""
import json
from pathlib import Path

from app.models.enums import ReportCategory, UserRole
from app.models.ml import MLModel
from app.models.report import IncidentReport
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


def _make_moderator(client, db_session, email="mod@example.com"):
    token = _register_and_login(client, email)
    user = db_session.query(User).filter(User.email == email).first()
    user.role = UserRole.MODERATOR
    db_session.commit()
    return token


def test_similar_reports_honest_when_unconfigured(client, db_session):
    mod_token = _make_moderator(client, db_session)

    report = IncidentReport(
        category=ReportCategory.DAMAGE_TO_HERITAGE_STRUCTURE,
        approximate_location="Test Village",
        description="A long enough description of damage to a heritage wall for validation.",
        is_anonymous=True,
        reporter_consent_given=True,
    )
    db_session.add(report)
    db_session.commit()

    resp = client.get(f"/api/v1/reports/{report.id}/similar", headers={"Authorization": f"Bearer {mod_token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_configured"] is False
    assert body["items"] == []
    assert "train.py" in body["note"]


def test_similar_reports_requires_moderator(client, db_session):
    user_token = _register_and_login(client)
    report = IncidentReport(
        category=ReportCategory.DAMAGE_TO_HERITAGE_STRUCTURE,
        approximate_location="Test Village",
        description="A long enough description of damage to a heritage wall for validation.",
        is_anonymous=True,
        reporter_consent_given=True,
    )
    db_session.add(report)
    db_session.commit()

    resp = client.get(f"/api/v1/reports/{report.id}/similar", headers={"Authorization": f"Bearer {user_token}"})
    assert resp.status_code == 403


def test_similar_reports_finds_near_duplicate_with_trained_model(client, db_session, tmp_path):
    """
    Trains a tiny real TF-IDF vectorizer in-process (no synthetic eval harness
    needed here — that's covered separately by the ml/training script itself)
    and registers it as the active model, to verify the inference path end to
    end against the actual test database.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    import joblib

    mod_token = _make_moderator(client, db_session)

    original = IncidentReport(
        category=ReportCategory.THEFT_OR_VANDALISM,
        approximate_location="Example Town",
        description="A brass ceremonial lamp was stolen from the temple's inner sanctum overnight.",
        is_anonymous=True,
        reporter_consent_given=True,
    )
    near_duplicate = IncidentReport(
        category=ReportCategory.THEFT_OR_VANDALISM,
        approximate_location="Example Town",
        description="The temple's brass ceremonial lamp went missing from the inner sanctum during the night.",
        is_anonymous=True,
        reporter_consent_given=True,
    )
    unrelated = IncidentReport(
        category=ReportCategory.THEFT_OR_VANDALISM,
        approximate_location="Faraway City",
        description="A visitor complained about littering near the temple's parking area entrance.",
        is_anonymous=True,
        reporter_consent_given=True,
    )
    db_session.add_all([original, near_duplicate, unrelated])
    db_session.commit()

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    vectorizer.fit(
        [original.description, near_duplicate.description, unrelated.description]
    )
    artifact_path = tmp_path / "vectorizer.joblib"
    joblib.dump(vectorizer, artifact_path)

    model = MLModel(
        task_name="duplicate_detection",
        version_label="test-v1",
        artifact_path=str(artifact_path),
        algorithm="tfidf_cosine_similarity",
        hyperparameters_json=json.dumps({"similarity_threshold": 0.2}),
        is_active=True,
    )
    db_session.add(model)
    db_session.commit()

    resp = client.get(
        f"/api/v1/reports/{original.id}/similar", headers={"Authorization": f"Bearer {mod_token}"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_configured"] is True
    assert body["model_version"] == "test-v1"

    returned_ids = {item["report_id"] for item in body["items"]}
    assert str(near_duplicate.id) in returned_ids
    # The unrelated report about littering should not be surfaced as a duplicate.
    assert str(unrelated.id) not in returned_ids
