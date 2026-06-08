from __future__ import annotations

import json
import os
import re
from typing import Any, Protocol

from .models import ContextSnapshot


class LLMProvider(Protocol):
    def classify_intent(self, context: ContextSnapshot) -> dict[str, Any]: ...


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
    ) -> None:
        self.api_key = api_key or os.environ.get("ARK_API_KEY")
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self._fallback = HeuristicIntentProvider()

    def classify_intent(self, context: ContextSnapshot) -> dict[str, Any]:
        if not self.api_key:
            return self._fallback.classify_intent(context)

        try:
            from openai import OpenAI
        except ImportError:
            return self._fallback.classify_intent(context)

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
            data = self._fallback.classify_intent(context)
        return data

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
