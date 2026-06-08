from __future__ import annotations

from typing import Protocol

from ..core import ContextSnapshot, RecallPolicy, SceneAnchor, SceneMemory, Skill
from ..models import HeuristicSceneFormationProvider, SceneFormationProvider


class SkillCompiler(Protocol):
    def compile(self, context: ContextSnapshot, text: str, taught_by: str | None = None) -> SceneMemory: ...


class DefaultSkillCompiler:
    """Compiles a teaching moment into a trigger-attached skill.

    In product terms this does:

    Teach -> Compile Skill -> Attach Trigger

    The returned SceneMemory is the runtime artifact:
    trigger/anchor + recall policy + executable skills.
    """

    def __init__(self, provider: SceneFormationProvider | None = None) -> None:
        self.provider = provider or HeuristicSceneFormationProvider()

    def compile(self, context: ContextSnapshot, text: str, taught_by: str | None = None) -> SceneMemory:
        plan = self.provider.refine_scene_plan(context, text)
        anchor = self._compile_trigger(context, text, plan)
        recall_policy = self._compile_recall_policy(plan, anchor)
        skills = self._compile_skills(text)
        return SceneMemory(
            display_name=str(plan.get("display_name") or text),
            scene_type=str(plan.get("scene_type") or "phrase"),
            anchor=anchor,
            recall_policy=recall_policy,
            taught_by=taught_by,
            supporting_signals={
                "language_intent": context.language.intent,
                "event_types": [event.type for event in context.events[-5:]],
                "compiler_plan": plan,
            },
            skills=skills,
        )

    def _compile_trigger(self, context: ContextSnapshot, text: str, plan: dict) -> SceneAnchor:
        anchor_modality = plan.get("anchor_modality")
        obj = context.foreground_object()
        if anchor_modality == "vision" and obj:
            return SceneAnchor(
                modality="vision",
                label=plan.get("anchor_label") or obj.label or text,
                embedding=obj.embedding,
                metadata={"position": obj.position},
            )
        if anchor_modality == "touch" or context.latest_event_type("touch."):
            event_type = plan.get("anchor_event_type") or context.latest_event_type("touch.")
            return SceneAnchor(modality="touch", event_type=event_type, label=event_type)
        if anchor_modality == "motion" or context.latest_event_type("motion."):
            event_type = plan.get("anchor_event_type") or context.latest_event_type("motion.")
            return SceneAnchor(modality="motion", event_type=event_type, label=event_type)
        return SceneAnchor(modality="language", label=str(plan.get("anchor_label") or text))

    def _compile_recall_policy(self, plan: dict, anchor: SceneAnchor) -> RecallPolicy:
        if anchor.modality == "vision":
            return RecallPolicy(
                min_confidence=float(plan.get("min_confidence") or 0.65),
                require_user_question=bool(plan.get("require_user_question", True)),
                proactive_allowed=bool(plan.get("proactive_allowed", False)),
            )
        if anchor.modality in {"touch", "motion"}:
            return RecallPolicy(
                min_confidence=float(plan.get("min_confidence") or 0.7),
                proactive_allowed=bool(plan.get("proactive_allowed", True)),
            )
        return RecallPolicy(
            min_confidence=float(plan.get("min_confidence") or 0.75),
            require_user_question=bool(plan.get("require_user_question", True)),
        )

    def _compile_skills(self, text: str) -> list[Skill]:
        return [
            Skill(type="speech.say", payload={"text": text}),
            Skill(type="face.expression", payload={"value": "happy"}),
        ]
