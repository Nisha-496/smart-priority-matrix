from app.ai import advisor
from app.config import settings

from .conftest import add_task, register

LOGIN = {"email": "a@example.com", "password": "password123"}


def test_session_cookie_is_protected_and_works(client):
    register(client)
    response = client.post("/api/auth/login", json=LOGIN)
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert client.get("/api/auth/me").status_code == 200  # cookie alone is enough
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_forged_token_is_rejected(client):
    register(client)
    client.cookies.clear()
    bad = {"Authorization": "Bearer not.a.token"}
    assert client.get("/api/auth/me", headers=bad).status_code == 401


def test_repeated_wrong_passwords_are_blocked(client):
    register(client)
    wrong = {**LOGIN, "password": "wrong"}
    for _ in range(5):
        assert client.post("/api/auth/login", json=wrong).status_code == 401
    assert client.post("/api/auth/login", json=LOGIN).status_code == 429


def test_password_change_ends_old_sessions(client):
    old = register(client)
    body = {"current_password": "wrong", "new_password": "new-password-1"}
    assert client.post("/api/auth/password", json=body, headers=old).status_code == 403
    body["current_password"] = "password123"
    new = client.post("/api/auth/password", json=body, headers=old).json()["token"]
    client.cookies.clear()
    assert client.get("/api/auth/me", headers=old).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {new}"}).status_code == 200


def test_export_and_delete_account(setup):
    client, headers, base = setup
    add_task(setup, "Mine")
    other = register(client, "b@example.com")
    client.post("/api/projects", json={"name": "Theirs"}, headers=other)

    data = client.get("/api/auth/export", headers=headers).json()
    assert data["account"]["email"] == "a@example.com" and "password_hash" not in data["account"]
    assert [p["name"] for p in data["projects"]] == ["Demo"]
    assert data["projects"][0]["tasks"][0]["title"] == "Mine"

    url = "/api/auth/delete-account"
    assert client.post(url, json={"password": "wrong"}, headers=headers).status_code == 403
    assert client.post(url, json={"password": "password123"}, headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert len(client.get("/api/projects", headers=other).json()) == 1


def test_security_headers(client):
    response = client.get("/api/health")
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert response.headers["cache-control"] == "no-store"


def test_nothing_is_sent_to_the_model_without_consent(setup, monkeypatch):
    client, headers, base = setup
    add_task(setup, "Secret plan")
    monkeypatch.setattr(settings, "ai_base_url", "http://ai.invalid/v1")
    monkeypatch.setattr(settings, "ai_model", "some-model")
    calls = []
    monkeypatch.setattr(advisor.httpx, "post", lambda *a, **k: calls.append(1))
    rec = client.post(f"{base}/recommendations", json={}, headers=headers).json()
    client.post(f"{base}/risks/summary", json={}, headers=headers)
    assert calls == [] and "did not allow" in rec["notice"]


def test_csv_reports_neutralise_formulas_and_are_private(setup):
    client, headers, base = setup
    add_task(setup, "=HYPERLINK(1)")
    report = client.get(f"{base}/reports/tasks.csv", headers=headers)
    assert report.status_code == 200 and "'=HYPERLINK(1)" in report.text
    for name in ("risks", "decisions"):
        assert client.get(f"{base}/reports/{name}.csv", headers=headers).status_code == 200
    client.cookies.clear()
    other = register(client, "b@example.com")
    assert client.get(f"{base}/reports/tasks.csv", headers=other).status_code == 404


def test_delete_risk_and_recommendation_evaluation(setup):
    client, headers, base = setup
    task = add_task(setup, "A")
    risk = client.post(f"{base}/risks", headers=headers,
                       json={"title": "R", "probability": 2, "impact": 2}).json()
    assert client.delete(f"{base}/risks/{risk['id']}", headers=headers).status_code == 204
    rec = client.post(f"{base}/recommendations", json={}, headers=headers).json()
    client.post(f"{base}/recommendations/{rec['id']}/decide", headers=headers,
                json={"task_id": task["id"], "action": "accepted"})
    result = client.get(f"{base}/analytics", headers=headers).json()["recommendation_evaluation"]
    assert result == [{"source": "rule-based", "accepted": 1, "edited": 0, "rejected": 0,
                       "acceptance_rate": 100}]


def test_model_cannot_rank_blocked_work_above_ready_work(setup, monkeypatch):
    client, headers, base = setup
    first, second = add_task(setup, "First"), add_task(setup, "Second")
    client.post(f"{base}/dependencies", headers=headers,
                json={"predecessor_id": first["id"], "successor_id": second["id"]})
    monkeypatch.setattr(settings, "ai_base_url", "http://ai.invalid/v1")
    monkeypatch.setattr(settings, "ai_model", "some-model")
    items = ", ".join(f'{{"task_id": {t["id"]}, "suggested_priority": "High", "reason": "r"}}'
                      for t in (second, first))
    monkeypatch.setattr(advisor, "_chat", lambda *a, **k: f'{{"summary": "s", "items": [{items}]}}')
    rec = client.post(f"{base}/recommendations", json={"use_ai": True}, headers=headers).json()
    assert rec["source"] == "some-model"
    assert [i["task_id"] for i in rec["items"]] == [first["id"], second["id"]]
    assert "currently blocked" in rec["items"][1]["facts"]
