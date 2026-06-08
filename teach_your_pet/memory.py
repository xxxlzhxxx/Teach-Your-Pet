from __future__ import annotations

from collections import deque
from time import time
from typing import Protocol

from .models import ContextSnapshot, Event, LanguageState, SceneMemory, VisionObject


class SceneStore(Protocol):
    def add(self, scene: SceneMemory) -> SceneMemory: ...

    def list(self) -> list[SceneMemory]: ...

    def get(self, scene_id: str) -> SceneMemory | None: ...

    def update(self, scene_id: str, patch: dict) -> SceneMemory | None: ...

    def delete(self, scene_id: str) -> bool: ...


class ShortTermMemory:
    def __init__(self, max_events: int = 40, ttl_seconds: float = 90.0) -> None:
        self.max_events = max_events
        self.ttl_seconds = ttl_seconds
        self._events: deque[Event] = deque(maxlen=max_events)
        self.session_state: dict = {}

    def add_event(self, event: Event) -> None:
        self._events.append(event)
        self._evict_expired()

    def current(self) -> ContextSnapshot:
        self._evict_expired()
        events = list(self._events)
        snapshot = ContextSnapshot(events=events, session_state=dict(self.session_state))
        snapshot.language = self._language_state(events)
        snapshot.vision_objects = self._vision_objects(events)
        snapshot.touch = self._latest_payload(events, "touch.")
        snapshot.motion = self._latest_payload(events, "motion.")
        snapshot.device = self._latest_payload(events, "device.")
        return snapshot

    def mark_pending_teach(self, data: dict) -> None:
        self.session_state["teaching_pending_confirmation"] = data

    def pop_pending_teach(self) -> dict | None:
        return self.session_state.pop("teaching_pending_confirmation", None)

    def _evict_expired(self) -> None:
        cutoff = time() - self.ttl_seconds
        while self._events and self._events[0].timestamp < cutoff:
            self._events.popleft()

    def _language_state(self, events: list[Event]) -> LanguageState:
        for event in reversed(events):
            if event.type == "audio.user_speech":
                payload = event.payload
                return LanguageState(
                    transcript=payload.get("transcript"),
                    intent=payload.get("intent"),
                    confidence=event.confidence,
                    speaker_id=payload.get("speakerId") or payload.get("speaker_id"),
                    taught_text=payload.get("taughtText") or payload.get("taught_text"),
                )
        return LanguageState()

    def _vision_objects(self, events: list[Event]) -> list[VisionObject]:
        objects: list[VisionObject] = []
        for event in events:
            if event.type == "vision.object_detected":
                payload = event.payload
                objects.append(
                    VisionObject(
                        label=payload.get("label"),
                        embedding=payload.get("embedding"),
                        confidence=event.confidence,
                        position=payload.get("position"),
                    )
                )
        return objects

    def _latest_payload(self, events: list[Event], prefix: str) -> dict:
        for event in reversed(events):
            if event.type.startswith(prefix):
                return dict(event.payload)
        return {}


class InMemorySceneStore:
    def __init__(self) -> None:
        self._scenes: dict[str, SceneMemory] = {}

    def add(self, scene: SceneMemory) -> SceneMemory:
        self._scenes[scene.id] = scene
        return scene

    def list(self) -> list[SceneMemory]:
        return list(self._scenes.values())

    def get(self, scene_id: str) -> SceneMemory | None:
        return self._scenes.get(scene_id)

    def update(self, scene_id: str, patch: dict) -> SceneMemory | None:
        scene = self._scenes.get(scene_id)
        if scene is None:
            return None
        for key, value in patch.items():
            if hasattr(scene, key):
                setattr(scene, key, value)
        return scene

    def delete(self, scene_id: str) -> bool:
        return self._scenes.pop(scene_id, None) is not None
