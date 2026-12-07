def test_public_stats_are_real_zero_on_empty_db(client):
    resp = client.get("/api/v1/public/stats")
    assert resp.status_code == 200
    body = resp.json()
    assert body["verified_temples"] == 0
    assert body["resolved_reports"] == 0
    assert "note" in body


def test_public_stats_reflect_real_rows(client, db_session):
    from app.models.enums import HeritageCategory, VerificationStatus
    from app.models.temple import Temple

    temple = Temple(
        name="Test Temple",
        slug="test-temple",
        state="Tamil Nadu",
        district="Thanjavur",
        heritage_category=HeritageCategory.ANCIENT_TEMPLE,
        verification_status=VerificationStatus.VERIFIED,
    )
    db_session.add(temple)
    db_session.commit()

    resp = client.get("/api/v1/public/stats")
    body = resp.json()
    assert body["verified_temples"] == 1
    assert body["total_temples_tracked"] == 1
