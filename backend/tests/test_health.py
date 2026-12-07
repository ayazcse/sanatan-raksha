def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "ai_configured" in body


def test_root(client):
    resp = client.get("/")
    assert resp.status_code == 200
