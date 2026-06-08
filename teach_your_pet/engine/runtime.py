from __future__ import annotations

from ..core import (
    EngineConfig,
    Event,
    ExpressionCommand,
    InteractionRoute,
    RespondDecision,
    RouteDecision,
    TeachResult,
)
from ..memory import InMemorySceneStore, SceneStore, ShortTermMemory
from ..models import LLMProvider, ModelRegistry, ResponseProvider, SceneFormationProvider
from ..responding import RespondModule
from ..router import ConfigurableRouter, RouterConfig
from ..safety import BasicSafetyPolicy, SafetyPolicy
from ..teaching import TeachingModule


class TeachYourPetEngine:
    def __init__(
        self,
        config: EngineConfig | None = None,
        *,
        scene_store: SceneStore | None = None,
        short_term_memory: ShortTermMemory | None = None,
        router: ConfigurableRouter | None = None,
        router_config: RouterConfig | None = None,
        intent_provider: LLMProvider | None = None,
        scene_provider: SceneFormationProvider | None = None,
        response_provider: ResponseProvider | None = None,
        model_registry: ModelRegistry | None = None,
        safety_policy: SafetyPolicy | None = None,
    ) -> None:
        self.config = config or EngineConfig()
        self.short_term = short_term_memory or ShortTermMemory()
        self.scenes = scene_store or InMemorySceneStore()
        self.models = model_registry or ModelRegistry(
            router=intent_provider,
            teaching=scene_provider,
            respond=response_provider,
            config=self.config.models,
        )
        self.intent_provider = self.models.router
        self.router = router or ConfigurableRouter(router_config, self.intent_provider)
        self.safety = safety_policy or BasicSafetyPolicy(self.config)
        self.teaching = TeachingModule(
            self.scenes,
            self.short_term,
            self.safety,
            scene_provider=self.models.teaching,
        )
        self.responding = RespondModule(
            self.scenes,
            self.safety,
            self.config,
            response_provider=self.models.respond,
        )
        self._last_context = None

    def observe(self, event: Event | dict) -> None:
        if isinstance(event, dict):
            event = Event(**event)
        self.short_term.add_event(event)

    def context(self):
        return self.short_term.current()

    def route(self) -> RouteDecision:
        context = self.context()
        decision = self.router.route(context, self.scenes)
        self._last_context = context
        return decision

    def teach(self, text: str | None = None) -> TeachResult:
        context = self._last_context or self.context()
        return self.teaching.teach(context, text=text, taught_by=self.config.user_id)

    def respond(self) -> RespondDecision:
        return self.responding.respond(self._last_context or self.context())

    def feedback(self, type: str, corrected_text: str | None = None) -> None:
        if type == "positive":
            self.teaching.confirm_pending(True)
            return
        if type == "negative":
            self.teaching.confirm_pending(False)
            return
        if type == "correction" and corrected_text:
            self.teach(corrected_text)
            return

    def express(self, decision: RespondDecision | TeachResult | ExpressionCommand | None) -> list[ExpressionCommand]:
        if decision is None:
            return []
        if isinstance(decision, ExpressionCommand):
            return [decision]
        if isinstance(decision, TeachResult):
            return [decision.first_expression] if decision.first_expression else []
        return decision.commands

    def step(self, event: Event | dict | None = None) -> dict:
        if event is not None:
            self.observe(event)
        route = self.route()
        if route.route == InteractionRoute.TEACH:
            result = self.teach()
            return {"route": route.route.value, "result": result, "commands": self.express(result)}
        if route.route == InteractionRoute.CONFIRM_TEACH:
            output = ExpressionCommand("speaker.sound", {"sound": "curious_repeat"})
            return {"route": route.route.value, "result": output, "commands": [output]}
        if route.route == InteractionRoute.RESPOND:
            result = self.respond()
            return {"route": route.route.value, "result": result, "commands": self.express(result)}
        if route.route == InteractionRoute.CORRECT:
            text = (self._last_context or self.context()).language.taught_text
            result = self.teach(text) if text else None
            return {"route": route.route.value, "result": result, "commands": self.express(result)}
        if route.route == InteractionRoute.NON_VERBAL:
            result = self.responding._non_verbal("wake_without_route")
            return {"route": route.route.value, "result": result, "commands": self.express(result)}
        return {"route": route.route.value, "result": None, "commands": []}


TeachableSpeechEngine = TeachYourPetEngine
