from __future__ import annotations

from ..core import (
    ContextSnapshot,
    ExpressionCommand,
    SceneMemory,
    TeachResult,
)
from ..compiler import DefaultSkillCompiler, SkillCompiler
from ..memory import SceneStore, ShortTermMemory
from ..models import SceneFormationProvider
from ..safety import SafetyPolicy


class TeachingModule:
    def __init__(
        self,
        scenes: SceneStore,
        short_term: ShortTermMemory,
        safety: SafetyPolicy,
        compiler: SkillCompiler | None = None,
        scene_provider: SceneFormationProvider | None = None,
    ) -> None:
        self.scenes = scenes
        self.short_term = short_term
        self.safety = safety
        self.compiler = compiler or DefaultSkillCompiler(scene_provider)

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

        scene = self.compiler.compile(context, taught_text, taught_by=taught_by)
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
