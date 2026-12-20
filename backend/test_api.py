import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client():
    return TestClient(main.app)


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_schema(client):
    response = client.get("/api/schema")

    assert response.status_code == 200
    assert "message" in response.json()


def test_stats(client):
    response = client.get("/api/stats")

    assert response.status_code == 200
    data = response.json()

    assert "total_jobs" in data
    assert data["total_jobs"] > 0


def test_chat_empty_question(client):
    response = client.post(
        "/api/chat",
        json={"question": "   "}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "error"
    assert data["answer"] == "Please enter a question."


def test_chat_weather_is_out_of_scope(client):
    response = client.post(
        "/api/chat",
        json={"question": "What is the weather today?"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "out_of_scope"
    assert data["intent"] == "out_of_scope"
    assert data["sources"] == []


def test_chat_unsafe_sql_is_blocked(client):
    response = client.post(
        "/api/chat",
        json={"question": "DROP TABLE jobs;"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "blocked"
    assert data["intent"] == "unsafe_sql"
    assert data["sources"] == []


def test_chat_job_roles(client):
    response = client.post(
        "/api/chat",
        json={"question": "What are the best job roles?"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "sql"
    assert data["intent"] == "job_role_ranking"
    assert "columns" in data
    assert "rows" in data
    assert data["row_count"] > 0


def test_chat_fresher_jobs(client):
    response = client.post(
        "/api/chat",
        json={"question": "What are the best jobs for freshers?"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "sql"
    assert data["intent"] == "fresher_roles"
    assert data["row_count"] > 0


def test_chat_career_roadmap(client, monkeypatch):
    def fake_rag(question):
        return {
            "answer": "Data Scientist roadmap",
            "sources": [
                {
                    "title": "Role: Data Scientist",
                    "score": 0.66
                }
            ]
        }

    monkeypatch.setattr(main, "answer_with_rag", fake_rag)

    response = client.post(
        "/api/chat",
        json={"question": "How do I become a Data Scientist?"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == "rag"
    assert data["intent"] == "career_roadmap"
    assert data["answer"] == "Data Scientist roadmap"
    assert len(data["sources"]) == 1