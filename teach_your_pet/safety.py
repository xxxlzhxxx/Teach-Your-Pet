from __future__ import annotations

from typing import Protocol

from .models import ContextSnapshot, EngineConfig, SceneMemory


class SafetyPolicy(Protocol):
    def can_teach(self, text: str, context: ContextSnapshot) -> tuple[bool, str | None]: ...

    def can_speak(self, scene: SceneMemory, context: ContextSnapshot) -> tuple[bool, str | None]: ...


class BasicSafetyPolicy:
    def __init__(self, config: EngineConfig) -> None:
        self.config = config
        self.blocked_terms = {"杀", "死", "笨蛋", "傻逼", "fuck"}

    def can_teach(self, text: str, context: ContextSnapshot) -> tuple[bool, str | None]:
        lowered = text.lower()
        if any(term in lowered for term in self.blocked_terms):
            return False, "blocked_term"
        if self.config.child_mode and any(token in lowered for token in ("密码", "身份证", "银行卡")):
            return False, "private_information"
        if not self.config.allow_stranger_teaching:
            speaker = context.language.speaker_id
            if speaker and speaker != self.config.user_id:
                return False, "unauthorized_teacher"
        return True, None

    def can_speak(self, scene: SceneMemory, context: ContextSnapshot) -> tuple[bool, str | None]:
        for skill in scene.skills:
            text = str(skill.payload.get("text", "")).lower()
            if any(term in text for term in self.blocked_terms):
                return False, "blocked_term"
        return True, None
