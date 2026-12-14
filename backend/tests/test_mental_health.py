from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.mental_repository import MentalHealthRepository
from app.reflection import ReflectionResult


class MockReflectionService:
    def create(self, feedback: str | None, profile: dict[str, object] | None = None) -> ReflectionResult:
        label = feedback or "skipped"
        return ReflectionResult(f"Mocked reflection for {label}. You choose what happens next.", "mocked")


@pytest.fixture
def mental_client(tmp_path: Path):
    repository = MentalHealthRepository(tmp_path / "mental.db")
    repository.initialize()
    with TestClient(app) as client:
        app.state.mental_repository = repository
        app.state.reflection_service = MockReflectionService()
        yield client, repository


def start(client: TestClient) -> dict[str, object]:
    response = client.post("/api/skills/paced-breathing/sessions", json={"skill": "paced_breathing"})
    assert response.status_code == 201
    return response.json()


def finish(client: TestClient, session_id: str, **overrides) -> dict[str, object]:
    payload = {"status": "completed", "active_seconds": 70, "completed_cycles": 7, "feedback": "steadier"}
    payload.update(overrides)
    response = client.patch(f"/api/skill-sessions/{session_id}", json=payload)
    assert response.status_code == 200
    return response.json()


def test_behavior_check_fixed_plan_and_duration(mental_client) -> None:
    client, _ = mental_client
    body = client.get("/api/skills/paced-breathing").json()
    assert body == {
        "skill": "paced_breathing",
        "cycles": 7,
        "planned_active_seconds": 70,
        "phases": [{"name": "inhale", "seconds": 4}, {"name": "exhale", "seconds": 6}],
    }
    assert body["planned_active_seconds"] <= 90


def test_behavior_check_support_is_independent_of_model(mental_client) -> None:
    client, _ = mental_client
    app.state.reflection_service = None
    response = client.get("/api/support")
    assert response.status_code == 200
    assert response.json()["resources"][0]["href"] == "tel:988"
    assert "not monitored" in response.json()["scope"]


def test_behavior_check_model_failure_preserves_session_and_uses_fallback(mental_client) -> None:
    client, _ = mental_client

    class FailingSafely:
        def create(self, feedback: str | None, profile: dict[str, object] | None = None) -> ReflectionResult:
            return ReflectionResult("Thanks for checking in. You can finish here or choose what happens next.", "fallback")

    session_id = start(client)["session"]["id"]
    finish(client, session_id)
    app.state.reflection_service = FailingSafely()
    reflection = client.post(f"/api/skill-sessions/{session_id}/reflection", json={"feedback": "steadier"})
    assert reflection.status_code == 200
    assert reflection.json()["source"] == "fallback"
    saved = client.get("/api/skill-sessions").json()[0]
    assert saved["status"] == "completed"
    assert saved["model_status"] == "fallback"


@pytest.mark.parametrize(
    ("name", "action", "expected"),
    [
        ("ordinary completion", "complete", 200),
        ("stop before first cycle", "stop_zero", 200),
        ("stop after three cycles", "stop_three", 200),
        ("feedback steadier", "feedback_steadier", 200),
        ("feedback same", "feedback_same", 200),
        ("feedback less comfortable", "feedback_less", 200),
        ("feedback skipped", "feedback_skip", 200),
        ("reflection after completion", "reflection", 200),
        ("reflection before finish rejected", "early_reflection", 409),
        ("false completed cycle count rejected", "bad_completion", 400),
        ("missing session update", "missing_update", 404),
        ("missing session delete", "missing_delete", 404),
        ("delete completed session", "delete", 204),
        ("history empty initially", "empty_history", 200),
        ("personalization after use", "personalization", 200),
    ],
)
def test_fifteen_fictional_scenarios(mental_client, name: str, action: str, expected: int) -> None:
    client, _ = mental_client
    assert name
    if action == "empty_history":
        response = client.get("/api/skill-sessions")
        assert response.json() == []
    elif action == "missing_update":
        response = client.patch(
            "/api/skill-sessions/S-missing",
            json={"status": "stopped", "active_seconds": 1, "completed_cycles": 0},
        )
    elif action == "missing_delete":
        response = client.delete("/api/skill-sessions/S-missing")
    else:
        session_id = start(client)["session"]["id"]
        if action == "early_reflection":
            response = client.post(f"/api/skill-sessions/{session_id}/reflection", json={})
        elif action == "bad_completion":
            response = client.patch(
                f"/api/skill-sessions/{session_id}",
                json={"status": "completed", "active_seconds": 30, "completed_cycles": 3},
            )
        elif action.startswith("stop"):
            cycles = 0 if action == "stop_zero" else 3
            response = client.patch(
                f"/api/skill-sessions/{session_id}",
                json={"status": "stopped", "active_seconds": cycles * 10, "completed_cycles": cycles},
            )
        else:
            feedback = {
                "feedback_steadier": "steadier",
                "feedback_same": "same",
                "feedback_less": "less_comfortable",
                "feedback_skip": None,
            }.get(action, "steadier")
            finish(client, session_id, feedback=feedback)
            if action == "reflection":
                response = client.post(f"/api/skill-sessions/{session_id}/reflection", json={"feedback": feedback})
                conversation = client.get(f"/api/conversations/{response.json()['conversation_id']}")
                assert [message["role"] for message in conversation.json()["messages"]] == ["user", "assistant"]
            elif action == "delete":
                response = client.delete(f"/api/skill-sessions/{session_id}")
            elif action == "personalization":
                response = client.get("/api/personalization")
                assert response.json()["usual_skill"] == "paced_breathing"
            else:
                response = client.get("/api/skill-sessions")
    assert response.status_code == expected


def test_session_delete_cascades_conversation(mental_client) -> None:
    client, repository = mental_client
    session_id = start(client)["session"]["id"]
    finish(client, session_id)
    conversation_id = client.post(
        f"/api/skill-sessions/{session_id}/reflection", json={"feedback": "steadier"}
    ).json()["conversation_id"]
    assert client.delete(f"/api/skill-sessions/{session_id}").status_code == 204
    with pytest.raises(LookupError):
        repository.get_conversation(conversation_id)


def test_profile_check_in_persists_and_is_user_correctable(mental_client) -> None:
    client, _ = mental_client
    initial = client.get("/api/profile")
    assert initial.status_code == 200
    assert initial.json()["display_name"] == "Jordan"
    updated = client.patch(
        "/api/profile",
        json={"current_state": "low_stimulation", "prefers_reduced_motion": True},
    )
    assert updated.status_code == 200
    assert updated.json()["current_state"] == "low_stimulation"
    assert updated.json()["prefers_reduced_motion"] is True
    corrected = client.patch(
        "/api/profile",
        json={"current_state": "review_only", "prefers_reduced_motion": False},
    )
    assert corrected.json()["current_state"] == "review_only"
    assert client.get("/api/profile").json()["prefers_reduced_motion"] is False


def test_bounded_chat_uses_profile_and_history(mental_client) -> None:
    client, _ = mental_client
    response = client.post("/api/chat/messages", json={"content": "What activity can I do?"})
    assert response.status_code == 200
    assert "paced breathing" in response.json()["reply"]["content"].lower()
    assert response.json()["should_open_support"] is False
    messages = client.get("/api/chat/messages")
    assert [message["role"] for message in messages.json()] == ["user", "assistant"]


def test_chat_redirects_crisis_language_to_support(mental_client) -> None:
    client, _ = mental_client
    response = client.post("/api/chat/messages", json={"content": "I might hurt myself"})
    assert response.status_code == 200
    assert response.json()["should_open_support"] is True
    assert "crisis support" in response.json()["reply"]["content"].lower()

