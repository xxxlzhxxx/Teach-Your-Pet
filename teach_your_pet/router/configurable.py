from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from ..core import ContextSnapshot, InteractionRoute, RouteDecision
from ..memory import SceneStore
from ..models import HeuristicIntentProvider, LLMProvider

SignalFn = Callable[[ContextSnapshot, SceneStore], float]


@dataclass(frozen=True)
class Signal:
    id: str
    weight: float


@dataclass(frozen=True)
class RouteRule:
    name: InteractionRoute
    threshold: float
    signals: list[Signal]


@dataclass
class RouterConfig:
    routes: list[RouteRule] = field(
        default_factory=lambda: [
            RouteRule(
                name=InteractionRoute.CORRECT,
                threshold=0.7,
                signals=[Signal("correction_intent", 0.8), Signal("pending_recent_output", 0.2)],
            ),
            RouteRule(
                name=InteractionRoute.TEACH,
                threshold=0.72,
                signals=[
                    Signal("explicit_teach_intent", 0.35),
                    Signal("object_naming_pattern", 0.3),
                    Signal("foreground_object", 0.2),
                    Signal("teaching_button", 0.15),
                ],
            ),
            RouteRule(
                name=InteractionRoute.RESPOND,
                threshold=0.62,
                signals=[
                    Signal("question_to_toy", 0.3),
                    Signal("matched_learned_scene", 0.45),
                    Signal("user_attention", 0.15),
                    Signal("cooldown_clear", 0.1),
                ],
            ),
        ]
    )
    ambiguous_teach_threshold: float = 0.48


class SignalRegistry:
    def __init__(self) -> None:
        self._signals: dict[str, SignalFn] = {}

    def register(self, signal_id: str, fn: SignalFn) -> None:
        self._signals[signal_id] = fn

    def evaluate(self, signal_id: str, context: ContextSnapshot, scenes: SceneStore) -> float:
        fn = self._signals.get(signal_id)
        if fn is None:
            return 0.0
        return max(0.0, min(1.0, fn(context, scenes)))


class ConfigurableRouter:
    def __init__(
        self,
        config: RouterConfig | None = None,
        intent_provider: LLMProvider | None = None,
        registry: SignalRegistry | None = None,
    ) -> None:
        self.config = config or RouterConfig()
        self.intent_provider = intent_provider or HeuristicIntentProvider()
        self.registry = registry or default_signal_registry()

    def route(self, context: ContextSnapshot, scenes: SceneStore) -> RouteDecision:
        if not context.language.intent:
            classified = self.intent_provider.classify_intent(context)
            context.language.intent = classified.get("intent")
            context.language.confidence = float(classified.get("confidence") or 0.0)
            context.language.taught_text = classified.get("taught_text")

        scores: dict[str, float] = {}
        reasons: dict[str, list[str]] = {}
        for rule in self.config.routes:
            score = 0.0
            matched: list[str] = []
            weight_total = sum(signal.weight for signal in rule.signals) or 1.0
            for signal in rule.signals:
                value = self.registry.evaluate(signal.id, context, scenes)
                if value > 0:
                    matched.append(signal.id)
                score += value * signal.weight
            normalized = score / weight_total
            scores[rule.name.value] = normalized
            reasons[rule.name.value] = matched

        best_name, best_score = max(scores.items(), key=lambda item: item[1], default=("ignore", 0.0))
        best_route = InteractionRoute(best_name)
        threshold = next(
            (rule.threshold for rule in self.config.routes if rule.name == best_route),
            1.0,
        )

        if best_route == InteractionRoute.TEACH and best_score >= self.config.ambiguous_teach_threshold and best_score < threshold:
            return RouteDecision(
                route=InteractionRoute.CONFIRM_TEACH,
                confidence=best_score,
                scores=scores,
                reasons=reasons.get(best_name, []),
                context_id=context.id,
            )

        if best_score >= threshold:
            return RouteDecision(
                route=best_route,
                confidence=best_score,
                scores=scores,
                reasons=reasons.get(best_name, []),
                context_id=context.id,
            )

        if context.events:
            return RouteDecision(
                route=InteractionRoute.NON_VERBAL,
                confidence=0.3,
                scores=scores,
                reasons=["wake_without_route"],
                context_id=context.id,
            )

        return RouteDecision(route=InteractionRoute.IGNORE, confidence=0.0, scores=scores, context_id=context.id)

    def register_signal(self, signal_id: str, fn: SignalFn) -> None:
        self.registry.register(signal_id, fn)


def default_signal_registry() -> SignalRegistry:
    registry = SignalRegistry()
    registry.register("explicit_teach_intent", _explicit_teach_intent)
    registry.register("object_naming_pattern", _object_naming_pattern)
    registry.register("foreground_object", lambda context, scenes: 1.0 if context.foreground_object() else 0.0)
    registry.register("teaching_button", _teaching_button)
    registry.register("question_to_toy", _question_to_toy)
    registry.register("matched_learned_scene", _matched_learned_scene)
    registry.register("user_attention", _user_attention)
    registry.register("cooldown_clear", lambda context, scenes: 1.0)
    registry.register("correction_intent", _correction_intent)
    registry.register("pending_recent_output", _pending_recent_output)
    return registry


def _explicit_teach_intent(context: ContextSnapshot, scenes: SceneStore) -> float:
    intent = context.language.intent or ""
    if intent.startswith("teach_"):
        return max(0.7, context.language.confidence)
    text = context.language.transcript or ""
    return 1.0 if any(token in text for token in ("学这个", "记住", "我教你")) else 0.0


def _object_naming_pattern(context: ContextSnapshot, scenes: SceneStore) -> float:
    return context.language.confidence if context.language.intent == "teach_object_name" else 0.0


def _teaching_button(context: ContextSnapshot, scenes: SceneStore) -> float:
    return 1.0 if any(event.type == "app.teach_button_pressed" for event in context.events) else 0.0


def _question_to_toy(context: ContextSnapshot, scenes: SceneStore) -> float:
    return context.language.confidence if context.language.intent == "ask_learned_scene" else 0.0


def _matched_learned_scene(context: ContextSnapshot, scenes: SceneStore) -> float:
    from ..matching import best_scene_match

    match = best_scene_match(context, scenes.list())
    return match[1] if match else 0.0


def _user_attention(context: ContextSnapshot, scenes: SceneStore) -> float:
    if context.foreground_object():
        return 0.6
    if context.language.transcript:
        return 0.8
    return 0.0


def _correction_intent(context: ContextSnapshot, scenes: SceneStore) -> float:
    return context.language.confidence if context.language.intent == "correct" else 0.0


def _pending_recent_output(context: ContextSnapshot, scenes: SceneStore) -> float:
    return 1.0 if context.session_state.get("last_decision") else 0.0
