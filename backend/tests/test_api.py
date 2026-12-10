from datetime import date, timedelta

import httpx

from app.ai import advisor
from app.config import settings

from .conftest import add_task, register


def test_auth(client):
    register(client)
    again = client.post("/api/auth/register",
                        json={"name": "X", "email": "A@example.com", "password": "password123"})
    assert again.status_code == 409
    wrong = client.post("/api/auth/login", json={"email": "a@example.com", "password": "nope"})
    assert wrong.status_code == 401
    right = client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"})
    assert right.status_code == 200
    client.cookies.clear()
    assert client.get("/api/projects").status_code == 401


def test_other_users_cannot_see_my_data(setup):
    client, _, base = setup
    task = add_task(setup, "Private")
    other = register(client, "b@example.com")
    for path in ("tasks", "risks", "dependencies", "decisions", "audit", "analytics", "recommendations"):
        assert client.get(f"{base}/{path}", headers=other).status_code == 404, path
    assert client.delete(f"{base}/tasks/{task['id']}", headers=other).status_code == 404

    # Using my own project to reach their task must fail too.
    mine = client.post("/api/projects", json={"name": "B"}, headers=other).json()["id"]
    assert client.delete(f"/api/projects/{mine}/tasks/{task['id']}", headers=other).status_code == 404


def test_validation(setup):
    client, headers, base = setup
    bad = client.post(f"{base}/tasks", json={"title": " ", "importance": 6, "urgency": 0}, headers=headers)
    assert bad.status_code == 422
    config = {"weights": {"importance": 50, "urgency": 50, "impact": 50, "deadline": 0, "blocking": 0},
              "important_threshold": 4, "urgent_threshold": 4}
    assert client.put(f"{base}/scoring", json=config, headers=headers).status_code == 422


def test_dependencies_block_and_reject_cycles(setup):
    client, headers, base = setup
    soon, later = date.today() + timedelta(days=2), date.today() + timedelta(days=9)
    a = add_task(setup, "Design", due_date=later.isoformat())
    b = add_task(setup, "API", due_date=soon.isoformat())
    link = lambda x, y: client.post(f"{base}/dependencies", headers=headers,
                                    json={"predecessor_id": x["id"], "successor_id": y["id"]})
    assert link(a, b).status_code == 201
    assert link(a, b).status_code == 409
    assert link(b, a).status_code == 409
    assert link(a, a).status_code == 409

    tasks = {t["id"]: t for t in client.get(f"{base}/tasks", headers=headers).json()}
    assert tasks[b["id"]]["blocked"] and tasks[a["id"]]["blocking_count"] == 1
    assert client.get(f"{base}/dependencies", headers=headers).json()[0]["deadline_conflict"]
    impact = client.get(f"{base}/tasks/{a['id']}/impact", headers=headers).json()
    assert [t["id"] for t in impact] == [b["id"]]

    body = {"title": "Design", "importance": 3, "urgency": 3, "status": "Done"}
    client.put(f"{base}/tasks/{a['id']}", json=body, headers=headers)
    tasks = {t["id"]: t for t in client.get(f"{base}/tasks", headers=headers).json()}
    assert not tasks[b["id"]]["blocked"]


def test_manual_override_keeps_ratings_and_is_logged(setup):
    client, headers, base = setup
    task = add_task(setup, "Colour", importance=1, urgency=1)
    url = f"{base}/tasks/{task['id']}/override"
    assert client.post(url, json={"field": "quadrant", "value": "do_first", "reason": ""},
                       headers=headers).status_code == 422
    moved = client.post(url, json={"field": "quadrant", "value": "do_first", "reason": "Client asked"},
                        headers=headers).json()
    assert moved["quadrant"] == "do_first" and moved["calculated_quadrant"] == "defer"
    assert moved["importance"] == 1
    log = client.get(f"{base}/decisions", headers=headers).json()
    assert log[0]["action"] == "manual" and log[0]["original_value"] == "defer"

    client.delete(f"{base}/tasks/{task['id']}", headers=headers)
    log = client.get(f"{base}/decisions", headers=headers).json()
    assert log[0]["task_title"] == "Colour" and log[0]["task_id"] is None


def test_risks(setup):
    client, headers, base = setup
    body = {"title": "DB delay", "probability": 4, "impact": 4}
    risk = client.post(f"{base}/risks", json=body, headers=headers).json()
    assert risk["severity"] == 16 and risk["level"] == "Critical"
    updated = client.put(f"{base}/risks/{risk['id']}", json={**body, "impact": 1}, headers=headers).json()
    assert updated["level"] == "Low"
    assert client.post(f"{base}/risks/summary", json={}, headers=headers).json()["source"] == "rule-based"
    assert client.post(f"{base}/risks/{risk['id']}/mitigation", json={}, headers=headers).status_code == 200


def test_recommendations_never_change_tasks_by_themselves(setup):
    client, headers, base = setup
    assert client.post(f"{base}/recommendations", json={}, headers=headers).status_code == 400
    first = add_task(setup, "Security", importance=5, urgency=5, business_impact="High")
    second = add_task(setup, "Docs", importance=2, urgency=2)
    before = client.get(f"{base}/tasks", headers=headers).json()
    rec = client.post(f"{base}/recommendations", json={"question": "What first?"}, headers=headers).json()
    assert rec["source"] == "rule-based" and "not interpreted" in rec["notice"]
    assert rec["items"][0]["task_id"] == first["id"]
    assert client.get(f"{base}/tasks", headers=headers).json() == before

    url = f"{base}/recommendations/{rec['id']}/decide"
    assert client.post(url, json={"task_id": first["id"], "action": "rejected"},
                       headers=headers).status_code == 422
    edit = {"task_id": second["id"], "action": "edited", "final_priority": "High", "reason": "Audit due"}
    assert client.post(url, json=edit, headers=headers).status_code == 200
    assert client.post(url, json=edit, headers=headers).status_code == 409

    tasks = {t["id"]: t for t in client.get(f"{base}/tasks", headers=headers).json()}
    assert tasks[second["id"]]["priority"] == "High"
    assert tasks[second["id"]]["calculated_priority"] == "Low"
    log = client.get(f"{base}/decisions", headers=headers).json()[0]
    assert (log["original_value"], log["suggested_value"], log["final_value"]) == ("Low", "Low", "High")


def test_ai_failure_falls_back_to_rules(setup, monkeypatch):
    client, headers, base = setup
    add_task(setup, "Task")
    monkeypatch.setattr(settings, "ai_base_url", "http://ai.invalid/v1")
    monkeypatch.setattr(settings, "ai_model", "some-model")

    def fail(*args, **kwargs):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(advisor.httpx, "post", fail)
    rec = client.post(f"{base}/recommendations", json={"use_ai": True}, headers=headers).json()
    assert rec["source"] == "rule-based" and "failed" in rec["notice"]


def test_analytics(setup):
    client, headers, base = setup
    empty = client.get(f"{base}/analytics", headers=headers)
    assert empty.status_code == 200 and empty.json()["totals"]["tasks"] == 0
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    task = add_task(setup, "Late", importance=5, urgency=5, due_date=yesterday)
    add_task(setup, "Finished", status="Done", due_date=yesterday)
    client.post(f"{base}/tasks/{task['id']}/override", headers=headers,
                json={"field": "priority", "value": "Low", "reason": "Postponed"})
    data = client.get(f"{base}/analytics", headers=headers).json()
    assert data["totals"]["tasks"] == 2 and data["totals"]["overdue"] == 1
    assert data["by_quadrant"]["do_first"] == 1 and data["by_priority"]["Low"] == 1
    assert data["priority_changes"][0]["changes"] == 1


def test_deleting_a_project_removes_everything(setup):
    client, headers, base = setup
    a, b = add_task(setup, "A"), add_task(setup, "B")
    client.post(f"{base}/dependencies", headers=headers,
                json={"predecessor_id": a["id"], "successor_id": b["id"]})
    client.post(f"{base}/risks", headers=headers,
                json={"title": "R", "probability": 1, "impact": 1, "task_id": a["id"]})
    client.post(f"{base}/recommendations", json={}, headers=headers)
    assert client.delete(base, headers=headers).status_code == 204
    assert client.get("/api/projects", headers=headers).json() == []
