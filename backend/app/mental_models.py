from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


SessionStatus = Literal["active", "completed", "stopped"]
FeedbackChoice = Literal["steadier", "same", "less_comfortable"]
CurrentState = Literal["ready", "low_stimulation", "review_only"]


class BreathingPhase(BaseModel):
    name: Literal["inhale", "exhale"]
    seconds: int


class SkillPlan(BaseModel):
    skill: Literal["paced_breathing"] = "paced_breathing"
    cycles: int = 7
    planned_active_seconds: int = 70
    phases: list[BreathingPhase]


class SkillSessionStart(BaseModel):
    skill: Literal["paced_breathing"] = "paced_breathing"


class SkillSessionUpdate(BaseModel):
    status: Literal["completed", "stopped"]
    active_seconds: float = Field(ge=0, le=180)
    completed_cycles: int = Field(ge=0, le=7)
    feedback: FeedbackChoice | None = None


class SkillSessionRead(BaseModel):
    id: str
    skill: str
    started_at: datetime
    ended_at: datetime | None
    status: SessionStatus
    active_seconds: float
    completed_cycles: int
    feedback: FeedbackChoice | None
    model_status: str | None


class SkillSessionCreated(BaseModel):
    session: SkillSessionRead
    plan: SkillPlan


class ReflectionRequest(BaseModel):
    feedback: FeedbackChoice | None = None


class ReflectionRead(BaseModel):
    reflection: str
    source: Literal["live", "mocked", "fallback"]
    conversation_id: str


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class ConversationRead(BaseModel):
    id: str
    session_id: str
    created_at: datetime
    messages: list[ConversationMessage]


class SupportResource(BaseModel):
    label: str
    detail: str
    href: str


class SupportInfo(BaseModel):
    title: str
    immediate_danger: str
    scope: str
    resources: list[SupportResource]


class PersonalizationSummary(BaseModel):
    completed_sessions: int
    stopped_sessions: int
    usual_skill: Literal["paced_breathing"] | None
    last_feedback: FeedbackChoice | None
    suggestion: str


class UserProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=30)
    current_state: CurrentState
    prefers_reduced_motion: bool = False


class UserProfileRead(BaseModel):
    display_name: str
    current_state: CurrentState
    prefers_reduced_motion: bool
    updated_at: datetime


class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=500)


class ChatMessageRead(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class ChatReply(BaseModel):
    reply: ChatMessageRead
    should_open_support: bool = False

