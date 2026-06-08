from __future__ import annotations

from typing import Protocol

from ..core import (
    ContextSnapshot,
    ExpressionCommand,
    RecallPolicy,
    SceneAnchor,
    SceneMemory,
    Skill,
    TeachResult,
)
from ..memory import SceneStore, ShortTermMemory
from ..models import HeuristicSceneFormationProvider, SceneFormationProvider
from ..safety import SafetyPolicy


class SceneFormationStrategy(Protocol):
    def form_scene(self, context: ContextSnapshot, text: str, taught_by: str | None = None) -> SceneMemory: ...


class DefaultSceneFormationStrategy:
    def __init__(self, provider: SceneFormationProvider | None = None) -> None:
        self.provider = provider or HeuristicSceneFormationProvider()

    def form_scene(self, context: ContextSnapshot, text: str, taught_by: str | None = None) -> SceneMemory:
        plan = self.provider.refine_scene_plan(context, text)
        anchor_modality = plan.get("anchor_modality")
        obj = context.foreground_object()
        if anchor_modality == "vision" and obj:
            anchor = SceneAnchor(
                modality="vision",
                label=plan.get("anchor_label") or obj.label or text,
                embedding=obj.embedding,
                metadata={"position": obj.position},
            )
            scene_type = str(plan.get("scene_type") or "object_naming")
            display_name = str(plan.get("display_name") or text)
            recall_policy = RecallPolicy(
                min_confidence=float(plan.get("min_confidence") or 0.65),
                require_user_question=bool(plan.get("require_user_question", True)),
                proactive_allowed=bool(plan.get("proactive_allowed", False)),
            )
        elif anchor_modality == "touch" or context.latest_event_type("touch."):
            event_type = plan.get("anchor_event_type") or context.latest_event_type("touch.")
            anchor = SceneAnchor(modality="touch", event_type=event_type, label=event_type)
            scene_type = str(plan.get("scene_type") or "touch_response")
            display_name = str(plan.get("display_name") or text)
            recall_policy = RecallPolicy(
                min_confidence=float(plan.get("min_confidence") or 0.7),
                proactive_allowed=bool(plan.get("proactive_allowed", True)),
            )
        elif anchor_modality == "motion" or context.latest_event_type("motion."):
            event_type = plan.get("anchor_event_type") or context.latest_event_type("motion.")
            anchor = SceneAnchor(modality="motion", event_type=event_type, label=event_type)
            scene_type = str(plan.get("scene_type") or "motion_response")
            display_name = str(plan.get("display_name") or text)
            recall_policy = RecallPolicy(
                min_confidence=float(plan.get("min_confidence") or 0.7),
                proactive_allowed=bool(plan.get("proactive_allowed", True)),
            )
        else:
            anchor = SceneAnchor(modality="language", label=str(plan.get("anchor_label") or text))
            scene_type = str(plan.get("scene_type") or "phrase")
            display_name = str(plan.get("display_name") or text)
            recall_policy = RecallPolicy(
                min_confidence=float(plan.get("min_confidence") or 0.75),
                require_user_question=bool(plan.get("require_user_question", True)),
            )

        return SceneMemory(
            display_name=display_name,
            scene_type=scene_type,
            anchor=anchor,
            recall_policy=recall_policy,
            taught_by=taught_by,
            supporting_signals={
                "language_intent": context.language.intent,
                "event_types": [event.type for event in context.events[-5:]],
            },
            skills=[
                Skill(type="speech.say", payload={"text": text}),
                Skill(type="face.expression", payload={"value": "happy"}),
            ],
        )


class TeachingModule:
    def __init__(
        self,
        scenes: SceneStore,
        short_term: ShortTermMemory,
        safety: SafetyPolicy,
        formation: SceneFormationStrategy | None = None,
        scene_provider: SceneFormationProvider | None = None,
    ) -> None:
        self.scenes = scenes
        self.short_term = short_term
        self.safety = safety
        self.formation = formation or DefaultSceneFormationStrategy(scene_provider)

    def teach(self, context: ContextSnapshot, text: str | None = None, taught_by: str | None = None) -> TeachResult:
        taught_text = (text or context.language.taught_text or "").strip()
        if not taught_text:
            return TeachResult(
                ok=False,
                reason="missing_taught_text",
                first_expression=ExpressionCommand("speaker.sound", {"sound": "confused_wu"}),
            )

        allowed, reason = self.safety.can_teach(taught_text, context)
        if not allowed:
            return TeachResult(
                ok=False,
                reason=reason,
                first_expression=ExpressionCommand("speaker.sound", {"sound": "refuse_soft"}),
            )

        scene = self.formation.form_scene(context, taught_text, taught_by=taught_by)
        self.scenes.add(scene)
        self.short_term.mark_pending_teach({"scene_id": scene.id, "text": taught_text})
        return TeachResult(
            ok=True,
            scene_id=scene.id,
            learned=True,
            first_expression=ExpressionCommand("speaker.speak", {"text": f"呜...{taught_text}？"}),
        )

    def confirm_pending(self, positive: bool) -> None:
        pending = self.short_term.pop_pending_teach()
        if not pending:
            return
        scene = self.scenes.get(pending["scene_id"])
        if not scene:
            return
        if positive:
            scene.positive_feedback += 1
            scene.mastery = min(1.0, scene.mastery + 0.2)
        else:
            scene.negative_feedback += 1
            scene.confidence = max(0.0, scene.confidence - 0.2)
