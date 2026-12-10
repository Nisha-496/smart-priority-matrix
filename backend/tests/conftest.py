import os

# Must be set before the app is imported. Tests never touch your real data or call an AI.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "sqlite://")
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["AI_BASE_URL"] = ""
os.environ["AI_MODEL"] = ""
os.environ["AI_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from app.security import account_limiter, ai_limiter, login_limiter, register_limiter


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    for limiter in (login_limiter, account_limiter, register_limiter, ai_limiter):
        limiter.reset()
    with TestClient(app) as c:
        yield c


def register(client, email="a@example.com"):
    response = client.post("/api/auth/register",
                           json={"name": "Test", "email": email, "password": "password123"})
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['token']}"}


@pytest.fixture
def setup(client):
    """A logged-in user with one empty project."""
    headers = register(client)
    pid = client.post("/api/projects", json={"name": "Demo"}, headers=headers).json()["id"]
    return client, headers, f"/api/projects/{pid}"


def add_task(setup, title, **extra):
    client, headers, base = setup
    body = {"title": title, "importance": 3, "urgency": 3, **extra}
    response = client.post(f"{base}/tasks", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
