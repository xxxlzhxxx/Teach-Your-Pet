# Teach-Your-Pet

A Python SDK skeleton for teachable speech products.

The default policy is learned-only speech:

```text
Unknown scene -> non-verbal expression
Learned scene -> execute user-taught skills
```

Core modules:

- Perception: structure multimodal events.
- Short-term memory: keep bounded session context.
- Router: route context to teach, respond, correct, ignore, or non-verbal.
- Teaching: turn a teaching moment into a scene memory asynchronously or synchronously.
- Long-term memory: store `scene -> skills`.
- Respond: retrieve learned scenes and execute skills.

## Turnkey model configuration

Teach-Your-Pet runs out of the box with a low-latency Ark seed mini default, and falls back to local heuristics when `ARK_API_KEY` or `openai` is unavailable.

Each module can use its own model:

```python
from teach_your_pet import (
    ChatModelConfig,
    EngineConfig,
    ModuleModelConfig,
    TeachYourPetEngine,
)

sdk = TeachYourPetEngine(
    EngineConfig(
        models=ModuleModelConfig(
            router=ChatModelConfig(
                provider="ark",
                model="ep-20260224155825-66kc4",
                timeout=1.5,
            ),
            teaching=ChatModelConfig(
                provider="ark",
                model="ep-20260224155825-66kc4",
                timeout=3.0,
            ),
            respond=ChatModelConfig(
                provider="heuristic",
            ),
        )
    )
)
```

Advanced users can also inject custom providers:

```python
sdk = TeachYourPetEngine(
    intent_provider=my_router_model,
    scene_provider=my_scene_formation_model,
    response_provider=my_expression_model,
)
```

Provider protocols are intentionally small:

- `classify_intent(context) -> dict`
- `refine_scene_plan(context, text) -> dict`
- `render_response(context, scene, skill, text) -> str`

Install for local development:

```bash
pip install -e ".[dev,llm]"
```

Run tests:

```bash
pytest
```
