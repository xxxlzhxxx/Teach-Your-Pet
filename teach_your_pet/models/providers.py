from __future__ import annotations

import json
import os
import re
from typing import Any, Protocol

from ..core import ChatModelConfig, ContextSnapshot, SceneMemory, Skill


class LLMProvider(Protocol):
    def classify_intent(self, context: ContextSnapshot) -> dict[str, Any]: ...


class SceneFormationProvider(Protocol):
    def refine_scene_plan(self, context: ContextSnapshot, text: str) -> dict[str, Any]: ...


class ResponseProvider(Protocol):
    def render_response(self, context: ContextSnapshot, scene: SceneMemory, skill: Skill, text: str) -> str: ...


class HeuristicIntentProvider:
    """Fast local fallback for MVP and tests."""

    TEACH_PREFIXES = ("学这个", "记住这个", "我教你", "跟我说")
    CORRECT_PREFIXES = ("不是", "不对", "别说", "不要说", "忘掉")
    QUESTION_PATTERNS = ("这是啥", "这是什么", "你还记得", "是什么")

    def classify_intent(self, context: ContextSnapshot) -> dict[str, Any]:
        text = (context.language.transcript or "").strip()
        if not text:
            return {"intent": "unknown", "confidence": 0.0}

        if any(text.startswith(prefix) for prefix in self.CORRECT_PREFIXES):
            corrected = self._extract_after_is(text)
            return {"intent": "correct", "confidence": 0.85, "taught_text": corrected}

        object_name = self._extract_object_name(text)
        if object_name:
            return {
                "intent": "teach_object_name",
                "confidence": 0.9,
                "taught_text": object_name,
            }

        if any(pattern in text for pattern in self.QUESTION_PATTERNS):
            return {"intent": "ask_learned_scene", "confidence": 0.8}

        if any(text.startswith(prefix) for prefix in self.TEACH_PREFIXES):
            taught = text
            for prefix in self.TEACH_PREFIXES:
                taught = taught.removeprefix(prefix).strip(" ，,。")
            return {"intent": "teach_phrase", "confidence": 0.75, "taught_text": taught}

        return {"intent": "casual", "confidence": 0.2}

    def _extract_object_name(self, text: str) -> str | None:
        if any(pattern in text for pattern in self.QUESTION_PATTERNS):
            return None
        patterns = [
            r"(?:这是|这个是|这个叫|它叫)(?P<name>[\w\u4e00-\u9fff]+)",
            r"(?:this is|it is|it's|called)\s+(?P<name>[\w -]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                return match.group("name").strip(" ，,。.!?")
        return None

    def _extract_after_is(self, text: str) -> str | None:
        match = re.search(r"是(?P<name>[\w\u4e00-\u9fff]+)", text)
        return match.group("name") if match else None


class HeuristicSceneFormationProvider:
    def refine_scene_plan(self, context: ContextSnapshot, text: str) -> dict[str, Any]:
        obj = context.foreground_object()
        if obj:
            return {
                "scene_type": "object_naming",
                "display_name": text,
                "anchor_modality": "vision",
                "anchor_label": obj.label or text,
                "require_user_question": True,
                "min_confidence": 0.65,
            }
        event_type = context.latest_event_type("touch.") or context.latest_event_type("motion.")
        if event_type:
            return {
                "scene_type": "event_response",
                "display_name": text,
                "anchor_modality": "touch" if event_type.startswith("touch.") else "motion",
                "anchor_label": event_type,
                "anchor_event_type": event_type,
                "proactive_allowed": True,
                "min_confidence": 0.7,
            }
        return {
            "scene_type": "phrase",
            "display_name": text,
            "anchor_modality": "language",
            "anchor_label": text,
            "require_user_question": True,
            "min_confidence": 0.75,
        }


class HeuristicResponseProvider:
    def render_response(self, context: ContextSnapshot, scene: SceneMemory, skill: Skill, text: str) -> str:
        mastery = max(scene.mastery, skill.mastery)
        if mastery < 0.35:
            return f"呜...{text}？"
        if mastery > 0.75:
            return f"{text}！"
        return text


class ArkSeedMiniProvider:
    """OpenAI-compatible Ark provider using doubao seed mini endpoint.

    Reads the API key from ARK_API_KEY by default. The endpoint id is the
    low-latency seed mini endpoint from LLM_env.md.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://ark.cn-beijing.volces.com/api/v3",
        model: str = "ep-20260224155825-66kc4",
        timeout: float = 3.0,
        api_key_env: str = "ARK_API_KEY",
    ) -> None:
        self.api_key = api_key or os.environ.get(api_key_env)
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self._intent_fallback = HeuristicIntentProvider()
        self._scene_fallback = HeuristicSceneFormationProvider()
        self._response_fallback = HeuristicResponseProvider()

    @classmethod
    def from_config(cls, config: ChatModelConfig) -> "ArkSeedMiniProvider":
        return cls(
            base_url=config.base_url,
            model=config.model,
            timeout=config.timeout,
            api_key_env=config.api_key_env,
        )

    def classify_intent(self, context: ContextSnapshot) -> dict[str, Any]:
        if not self.api_key:
            return self._intent_fallback.classify_intent(context)

        try:
            from openai import OpenAI
        except ImportError:
            return self._intent_fallback.classify_intent(context)

        client = OpenAI(base_url=self.base_url, api_key=self.api_key, timeout=self.timeout)
        prompt = self._build_prompt(context)
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是低延迟意图分类器。只返回 JSON，不要解释。"
                        "字段：intent, confidence, taught_text, anchor_hint。"
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            max_tokens=160,
        )
        content = response.choices[0].message.content or "{}"
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            data = self._intent_fallback.classify_intent(context)
        return data

    def refine_scene_plan(self, context: ContextSnapshot, text: str) -> dict[str, Any]:
        if not self.api_key:
            return self._scene_fallback.refine_scene_plan(context, text)

        payload = self._scene_payload(context, text)
        data = self._complete_json(
            system=(
                "你是玩具教学场景形成器。只返回 JSON。"
                "字段：scene_type, display_name, anchor_modality, anchor_label, "
                "anchor_event_type, require_user_question, proactive_allowed, min_confidence。"
            ),
            payload=payload,
            fallback=self._scene_fallback.refine_scene_plan(context, text),
            max_tokens=220,
        )
        return data

    def render_response(self, context: ContextSnapshot, scene: SceneMemory, skill: Skill, text: str) -> str:
        if not self.api_key:
            return self._response_fallback.render_response(context, scene, skill, text)

        payload = {
            "scene": {
                "display_name": scene.display_name,
                "scene_type": scene.scene_type,
                "mastery": scene.mastery,
            },
            "skill_text": text,
            "user_transcript": context.language.transcript,
            "rule": "只在用户教过的话术内做轻微变化；不要引入新事实。",
        }
        data = self._complete_json(
            system="你是低延迟玩具表达器。只返回 JSON，字段：text。",
            payload=payload,
            fallback={"text": self._response_fallback.render_response(context, scene, skill, text)},
            max_tokens=80,
        )
        return str(data.get("text") or text)

    def _build_prompt(self, context: ContextSnapshot) -> str:
        obj = context.foreground_object()
        payload = {
            "transcript": context.language.transcript,
            "foreground_object": obj.label if obj else None,
            "touch": context.touch,
            "motion": context.motion,
            "session_state": context.session_state,
            "allowed_intents": [
                "teach_object_name",
                "teach_phrase",
                "ask_learned_scene",
                "correct",
                "casual",
                "unknown",
            ],
        }
        return json.dumps(payload, ensure_ascii=False)

    def _scene_payload(self, context: ContextSnapshot, text: str) -> dict[str, Any]:
        obj = context.foreground_object()
        return {
            "taught_text": text,
            "intent": context.language.intent,
            "transcript": context.language.transcript,
            "foreground_object": obj.label if obj else None,
            "touch_event": context.latest_event_type("touch."),
            "motion_event": context.latest_event_type("motion."),
            "recent_event_types": [event.type for event in context.events[-8:]],
        }

    def _complete_json(self, system: str, payload: dict[str, Any], fallback: dict[str, Any], max_tokens: int) -> dict[str, Any]:
        try:
            from openai import OpenAI
        except ImportError:
            return fallback

        try:
            client = OpenAI(base_url=self.base_url, api_key=self.api_key, timeout=self.timeout)
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
                temperature=0,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception:
            return fallback


class ModelRegistry:
    def __init__(
        self,
        *,
        router: LLMProvider | None = None,
        teaching: SceneFormationProvider | None = None,
        respond: ResponseProvider | None = None,
        config: "ModuleModelConfig | None" = None,
    ) -> None:
        from ..core.types import ModuleModelConfig

        model_config = config or ModuleModelConfig()
        self.router = router or _provider_from_config(model_config.router, "router")
        self.teaching = teaching or _provider_from_config(model_config.teaching, "teaching")
        self.respond = respond or _provider_from_config(model_config.respond, "respond")


def _provider_from_config(config: ChatModelConfig, module: str):
    if config.provider == "heuristic":
        if module == "router":
            return HeuristicIntentProvider()
        if module == "teaching":
            return HeuristicSceneFormationProvider()
        return HeuristicResponseProvider()
    return ArkSeedMiniProvider.from_config(config)
