from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from time import time
from typing import Any, Literal
from uuid import uuid4


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class InteractionRoute(str, Enum):
    IGNORE = "ignore"
    NON_VERBAL = "non_verbal"
    TEACH = "teach"
    RESPOND = "respond"
    CORRECT = "correct"
    CONFIRM_TEACH = "confirm_teach"


@dataclass(frozen=True)
class Event:
    type: str
    confidence: float = 1.0
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time)
    source: str | None = None


@dataclass
class LanguageState:
    transcript: str | None = None
    intent: str | None = None
    confidence: float = 0.0
    speaker_id: str | None = None
    taught_text: str | None = None


@dataclass
class VisionObject:
    label: str | None = None
    embedding: list[float] | str | None = None
    confidence: float = 0.0
    position: str | None = None


@dataclass
class ContextSnapshot:
    id: str = field(default_factory=lambda: new_id("ctx"))
    timestamp: float = field(default_factory=time)
    events: list[Event] = field(default_factory=list)
    language: LanguageState = field(default_factory=LanguageState)
    vision_objects: list[VisionObject] = field(default_factory=list)
    touch: dict[str, Any] = field(default_factory=dict)
    motion: dict[str, Any] = field(default_factory=dict)
    device: dict[str, Any] = field(default_factory=dict)
    session_state: dict[str, Any] = field(default_factory=dict)

    def latest_event_type(self, prefix: str | None = None) -> str | None:
        for event in reversed(self.events):
            if prefix is None or event.type.startswith(prefix):
                return event.type
        return None

    def foreground_object(self) -> VisionObject | None:
        if not self.vision_objects:
            return None
        foreground = [obj for obj in self.vision_objects if obj.position == "foreground"]
        return max(foreground or self.vision_objects, key=lambda obj: obj.confidence)


@dataclass
class RouteDecision:
    route: InteractionRoute
    confidence: float
    scores: dict[str, float] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    context_id: str | None = None


@dataclass
class SceneAnchor:
    modality: Literal["vision", "audio", "language", "touch", "motion", "time", "context"]
    label: str | None = None
    embedding: list[float] | str | None = None
    event_type: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Skill:
    type: str
    payload: dict[str, Any]
    id: str = field(default_factory=lambda: new_id("skill"))
    mastery: float = 0.2


@dataclass
class RecallPolicy:
    min_confidence: float = 0.65
    require_user_question: bool = False
    cooldown_seconds: float = 30.0
    proactive_allowed: bool = False


@dataclass
class SceneMemory:
    display_name: str
    anchor: SceneAnchor
    skills: list[Skill]
    id: str = field(default_factory=lambda: new_id("scene"))
    scene_type: str = "generic"
    supporting_signals: dict[str, Any] = field(default_factory=dict)
    recall_policy: RecallPolicy = field(default_factory=RecallPolicy)
    confidence: float = 0.7
    mastery: float = 0.2
    usage_count: int = 0
    positive_feedback: int = 0
    negative_feedback: int = 0
    last_used_at: float | None = None
    taught_by: str | None = None
    created_at: float = field(default_factory=time)


@dataclass
class ExpressionCommand:
    type: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class RespondDecision:
    action: Literal["execute_skill", "non_verbal", "ignore", "blocked"]
    output: ExpressionCommand | None = None
    commands: list[ExpressionCommand] = field(default_factory=list)
    scene_id: str | None = None
    skill_id: str | None = None
    confidence: float = 0.0
    reason: str | None = None


@dataclass
class TeachResult:
    ok: bool
    scene_id: str | None = None
    learned: bool = False
    first_expression: ExpressionCommand | None = None
    reason: str | None = None


@dataclass
class ChatModelConfig:
    provider: Literal["ark", "heuristic", "custom"] = "ark"
    model: str = "ep-20260224155825-66kc4"
    base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    api_key_env: str = "ARK_API_KEY"
    timeout: float = 3.0


@dataclass
class ModuleModelConfig:
    router: ChatModelConfig = field(default_factory=ChatModelConfig)
    teaching: ChatModelConfig = field(default_factory=ChatModelConfig)
    respond: ChatModelConfig = field(default_factory=ChatModelConfig)
    safety: ChatModelConfig = field(default_factory=ChatModelConfig)


@dataclass
class EngineConfig:
    device_id: str = "toy"
    user_id: str = "default_user"
    locale: str = "zh-CN"
    speech_policy: Literal["learned_only", "developer_allowed"] = "learned_only"
    child_mode: bool = True
    allow_stranger_teaching: bool = False
    unknown_sound: str = "curious_wu"
    models: ModuleModelConfig = field(default_factory=ModuleModelConfig)
