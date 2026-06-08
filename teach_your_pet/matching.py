from __future__ import annotations

from time import time

from .models import ContextSnapshot, SceneMemory


def best_scene_match(context: ContextSnapshot, scenes: list[SceneMemory]) -> tuple[SceneMemory, float] | None:
    best: tuple[SceneMemory, float] | None = None
    for scene in scenes:
        score = scene_match_score(context, scene)
        if best is None or score > best[1]:
            best = (scene, score)
    if best and best[1] > 0:
        return best
    return None


def scene_match_score(context: ContextSnapshot, scene: SceneMemory) -> float:
    anchor = scene.anchor
    if anchor.modality == "vision":
        return _vision_score(context, scene)
    if anchor.modality == "touch":
        return _event_score(context, scene, "touch.")
    if anchor.modality == "motion":
        return _event_score(context, scene, "motion.")
    if anchor.modality == "language":
        return _language_score(context, scene)
    return 0.0


def can_recall_now(context: ContextSnapshot, scene: SceneMemory, score: float) -> bool:
    policy = scene.recall_policy
    if score < policy.min_confidence:
        return False
    if policy.require_user_question and context.language.intent != "ask_learned_scene":
        return False
    if scene.last_used_at and time() - scene.last_used_at < policy.cooldown_seconds:
        return False
    if not policy.proactive_allowed and not context.language.transcript:
        return False
    return True


def _vision_score(context: ContextSnapshot, scene: SceneMemory) -> float:
    obj = context.foreground_object()
    if obj is None:
        return 0.0
    label_score = 0.0
    if scene.anchor.label and obj.label:
        label_score = 1.0 if scene.anchor.label.lower() == obj.label.lower() else 0.0
    # Placeholder for real embedding similarity. If both embeddings are present
    # but not numeric lists, treat the detector confidence as weak evidence.
    embedding_score = 0.0
    if scene.anchor.embedding and obj.embedding:
        embedding_score = _cosine(scene.anchor.embedding, obj.embedding) or min(obj.confidence, 0.55)
    return max(label_score, embedding_score) * obj.confidence


def _event_score(context: ContextSnapshot, scene: SceneMemory, prefix: str) -> float:
    event_type = context.latest_event_type(prefix)
    if event_type and event_type == scene.anchor.event_type:
        return 1.0
    return 0.0


def _language_score(context: ContextSnapshot, scene: SceneMemory) -> float:
    text = context.language.transcript or ""
    if scene.anchor.label and scene.anchor.label in text:
        return 0.8
    return 0.0


def _cosine(a: object, b: object) -> float | None:
    if not isinstance(a, list) or not isinstance(b, list) or len(a) != len(b) or not a:
        return None
    dot = sum(float(x) * float(y) for x, y in zip(a, b))
    norm_a = sum(float(x) * float(x) for x in a) ** 0.5
    norm_b = sum(float(y) * float(y) for y in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return None
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))
