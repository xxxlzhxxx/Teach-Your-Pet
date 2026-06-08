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

Install for local development:

```bash
pip install -e ".[dev,llm]"
```

Run tests:

```bash
pytest
```
