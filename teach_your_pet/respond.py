from __future__ import annotations

from time import time

from .matching import best_scene_match, can_recall_now
from .memory import SceneStore
from .models import ContextSnapshot, EngineConfig, ExpressionCommand, RespondDecision, SceneMemory, Skill
from .safety import SafetyPolicy


class RespondModule:
    def __init__(self, scenes: SceneStore, safety: SafetyPolicy, config: EngineConfig) -> None:
        self.scenes = scenes
        self.safety = safety
        self.config = config

    def respond(self, context: ContextSnapshot) -> RespondDecision:
        match = best_scene_match(context, self.scenes.list())
        if not match:
            return self._non_verbal("no_learned_scene_match")

        scene, score = match
        if not can_recall_now(context, scene, score):
            return self._non_verbal("learned_scene_not_recallable_now", confidence=score)

        allowed, reason = self.safety.can_speak(scene, context)
        if not allowed:
            return RespondDecision(action="blocked", reason=reason, confidence=score)

        skill = self._choose_speech_skill(scene)
        if skill is None:
            return self._non_verbal("no_speech_skill", confidence=score)

        text = self._render_text(skill, scene, score)
        scene.usage_count += 1
        scene.last_used_at = time()
        return RespondDecision(
            action="execute_skill",
            scene_id=scene.id,
            skill_id=skill.id,
            confidence=score,
            output=ExpressionCommand("speaker.speak", {"text": text}),
            commands=[
                ExpressionCommand("speaker.speak", {"text": text}),
                ExpressionCommand("face.expression", {"value": "happy"}),
            ],
        )

    def _choose_speech_skill(self, scene: SceneMemory) -> Skill | None:
        for skill in scene.skills:
            if skill.type == "speech.say":
                return skill
        return None

    def _render_text(self, skill: Skill, scene: SceneMemory, score: float) -> str:
        text = str(skill.payload.get("text", ""))
        mastery = max(scene.mastery, skill.mastery)
        if score < 0.72 or mastery < 0.35:
            return f"呜...{text}？"
        if mastery > 0.75:
            return f"{text}！"
        return text

    def _non_verbal(self, reason: str, confidence: float = 0.0) -> RespondDecision:
        command = ExpressionCommand("speaker.sound", {"sound": self.config.unknown_sound})
        return RespondDecision(
            action="non_verbal",
            output=command,
            commands=[command, ExpressionCommand("face.expression", {"value": "curious"})],
            confidence=confidence,
            reason=reason,
        )
