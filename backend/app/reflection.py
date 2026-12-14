import json
from dataclasses import dataclass
from typing import Literal

import httpx


FALLBACK = "Thanks for checking in. You can finish here or choose what happens next."
MOCKED = {
    "steadier": "You marked this session as a little steadier. You can finish here or choose another paced-breathing session.",
    "same": "You marked this session as about the same. You can finish here or choose what happens next.",
    "less_comfortable": "You marked this session as less comfortable. It is okay to stop here and choose what happens next.",
    None: FALLBACK,
}


@dataclass(frozen=True)
class ReflectionResult:
    text: str
    source: Literal["live", "mocked", "fallback"]


class ReflectionService:
    def __init__(self, api_key: str | None, model: str, timeout_seconds: float = 8) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def create(self, feedback: str | None, profile: dict[str, object] | None = None) -> ReflectionResult:
        profile = profile or {}
        completed = int(profile.get("completed_sessions", 0))
        saved_profile = profile.get("profile", {}) if isinstance(profile.get("profile", {}), dict) else {}
        current_state = str(saved_profile.get("current_state", "ready"))
        if not self.api_key:
            prefix = "You completed another paced-breathing session. " if completed > 1 else ""
            state_copy = {
                "low_stimulation": "You asked to keep the experience simple. ",
                "review_only": "You chose to review rather than be routed automatically. ",
            }.get(current_state, "")
            return ReflectionResult(prefix + state_copy + MOCKED.get(feedback, FALLBACK), "mocked")
        schema = {
            "type": "object",
            "properties": {"reflection": {"type": "string"}},
            "required": ["reflection"],
            "additionalProperties": False,
        }
        prompt = (
            "You write neutral post-exercise copy for a coursework skills prototype. "
            "Use at most two short sentences. Do not diagnose, provide therapy, assess urgency, "
            "invent instructions, or imply monitoring. Acknowledge only the supplied selection. "
            "Offer only: finish here or choose what happens next. "
            f"The fictional user's selection is: {feedback or 'skipped'}. "
            f"Their local history contains {completed} completed sessions and "
            f"{int(profile.get('stopped_sessions', 0))} stopped sessions. "
            f"Their last saved feedback is {profile.get('last_feedback') or 'none'}. "
            f"Their user-selected current state is {current_state}. "
            f"Their reduced-motion preference is {bool(saved_profile.get('prefers_reduced_motion', False))}. "
            "Use this history only to acknowledge repeat use. Do not infer wellbeing or improvement."
        )
        try:
            response = httpx.post(
                "https://api.openai.com/v1/responses",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "input": prompt,
                    "store": False,
                    "text": {"format": {"type": "json_schema", "name": "reflection", "strict": True, "schema": schema}},
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            data = response.json()
            output_text = next(
                content["text"]
                for item in data.get("output", []) if item.get("type") == "message"
                for content in item.get("content", []) if content.get("type") == "output_text"
            )
            text = json.loads(output_text)["reflection"].strip()
            if not text or len(text) > 300:
                raise ValueError("Reflection failed validation")
            return ReflectionResult(text, "live")
        except (httpx.HTTPError, KeyError, StopIteration, TypeError, ValueError, json.JSONDecodeError):
            return ReflectionResult(FALLBACK, "fallback")

