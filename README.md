# Teach-Your-Pet

Teach-Your-Pet is a turnkey Python SDK for teachable speech products: AI toys, desktop pets, companion robots, and emotionally expressive devices.

The product idea is deliberately simple:

> A toy should not be born as a chatbot. It should start like a small pet or baby: it can make non-verbal sounds, then gradually learn human speech from its owner.

Default policy:

```text
Unknown scene -> non-verbal expression
Learned scene -> execute user-taught skills
```

That means the toy only speaks human language in scenes the user has taught. In every unknown scene, it responds with sounds, facial expression, motion, lights, or silence. This makes speech feel earned, contextual, and less awkward.

## Product Philosophy

Most AI toys try to solve speech by adding a general-purpose conversation model. That often creates awkward moments because the device does not know when speech is appropriate.

Teach-Your-Pet takes a different path:

```text
The user teaches the toy in a real moment.
The SDK turns that multimodal moment into a recallable scene.
Later, when a similar scene appears, the toy executes the user-taught reaction.
```

For example:

```text
User shows a carrot and says: "This is a carrot."
Toy: "wu... carrot?"
User: "Yes."

Later:
User shows the carrot and asks: "What is this?"
Toy: "Carrot!"
```

The SDK is not primarily a chatbot framework. It is a teaching compiler and runtime harness:

```text
Teach -> Compile Skill -> Attach Trigger -> Runtime Execute
```

In other words, a user teaching moment is compiled into a runtime artifact: a trigger/scene anchor plus one or more executable skills.

## Architecture

```mermaid
flowchart TD
  Input["Multimodal Input\nvision / audio / touch / motion / time"] --> Perception["1. Perception\nstructure raw signals"]
  Perception --> STM["2. Short-Term Memory\nsession context / recent event window"]
  STM --> Router["3. Router\nscore Teach / Respond / Correct / Ignore"]
  Router -->|Teach| Teaching["4. Teach\ncapture teaching moment"]
  Teaching --> Compiler["5. Compile Skill\nturn teaching into executable skills"]
  Compiler --> Trigger["6. Attach Trigger\nscene anchor + recall policy"]
  Trigger --> LTM["7. Long-Term Memory\ntrigger -> skills"]
  Router -->|Respond| Respond["8. Runtime Execute\nrecall trigger / run skills"]
  Router -->|Correct| Correction["Correction Path\nupdate existing memory"]
  Router -->|Ignore| NonVerbal["Non-Verbal Response\nsound / face / motion / lights"]

  Correction --> LTM
  LTM --> Router
  LTM --> Respond
  STM --> Teaching
  STM --> Respond

  Respond --> SkillExec["Skill Execution\nspeech / sound / face / motion / lights"]
  SkillExec --> Output["Device Output"]
  NonVerbal --> Output
```

### Core Modules

```text
teach_your_pet/core        shared dataclasses and config
teach_your_pet/compiler    compile teaching moments into trigger-attached skills
teach_your_pet/models      model providers and provider protocols
teach_your_pet/memory      short-term and long-term memory stores
teach_your_pet/router      configurable intent routing
teach_your_pet/teaching    scene formation and teaching flow
teach_your_pet/responding  learned-scene response execution
teach_your_pet/matching    scene matching and recall checks
teach_your_pet/safety      learning and speaking safety policy
teach_your_pet/engine      turnkey runtime facade
```

Tests are split by module under `tests/test_*.py`.

## Turnkey Model Configuration

Teach-Your-Pet runs out of the box with a low-latency Ark seed mini default and falls back to local heuristics when `ARK_API_KEY` or `openai` is unavailable.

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

Advanced users can inject custom providers:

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

## Quick Start

Install for local development:

```bash
pip install -e ".[dev,llm]"
```

Run the carrot demo:

```bash
python examples/carrot_demo.py
```

Run tests:

```bash
pytest
```

---

# Teach-Your-Pet 中文说明

Teach-Your-Pet 是一个面向 AI 玩具、桌面宠物、陪伴机器人和情感硬件的“可教学说话”Python SDK。

核心产品理念：

> 玩具不应该一出生就像聊天机器人一样会说很多话。它应该像小宠物或宝宝一样，先只会发出非语言声音，再被主人慢慢教会说人话。

默认策略：

```text
未知场景 -> 非语言表达
已学习场景 -> 执行用户教过的技能
```

也就是说，只有在用户教过的场景里，玩具才说人话。没有学过的场景，它只用声音、表情、动作、灯光或沉默来回应。这样可以让玩具的说话更有来源、更有边界感，也更不尴尬。

## 产品理念

很多 AI 玩具试图通过接入通用对话模型来解决“会说话”的问题。但真正难的是：设备不知道什么时候说话才合适。

Teach-Your-Pet 的路径是：

```text
用户在真实时刻教玩具一句话。
SDK 把这个多模态时刻变成可召回的场景。
未来遇到相似场景时，玩具执行用户教过的反应。
```

例子：

```text
用户拿着萝卜说：“这是萝卜。”
玩具：“呜...萝卜？”
用户：“对。”

之后：
用户再次拿萝卜问：“这是啥？”
玩具：“萝卜！”
```

这个 SDK 不是普通聊天机器人框架，而是一个“教学编译器 + 运行时”：

```text
Teach -> Compile Skill -> Attach Trigger -> Runtime Execute
教学 -> 编译技能 -> 绑定触发器 -> 运行时执行
```

也就是说，用户的一次教学会被编译成一个运行时产物：触发器/场景锚点，加上一组可执行 skills。

## 架构图

```mermaid
flowchart TD
  Input["多模态输入\n视觉 / 听觉 / 触觉 / 动作 / 时间"] --> Perception["1. 感知层\n结构化输入"]
  Perception --> STM["2. 短期记忆\n会话上下文 / 最近事件窗口"]
  STM --> Router["3. Router 意图路由层\nTeach / Respond / Correct / Ignore 打分"]
  Router -->|Teach| Teaching["4. Teach\n捕捉教学时刻"]
  Teaching --> Compiler["5. Compile Skill\n把教学编译成可执行技能"]
  Compiler --> Trigger["6. Attach Trigger\n场景锚点 + 召回策略"]
  Trigger --> LTM["7. 长期记忆\nTrigger -> Skills"]
  Router -->|Respond| Respond["8. Runtime Execute\n召回触发器 / 执行技能"]
  Router -->|Correct| Correction["纠正路径\n更新已有记忆"]
  Router -->|Ignore| NonVerbal["非语言回应\n呜呜 / 表情 / 动作 / 灯光"]

  Correction --> LTM
  LTM --> Router
  LTM --> Respond
  STM --> Teaching
  STM --> Respond

  Respond --> SkillExec["技能执行\n说话 / 声音 / 表情 / 动作 / 灯光"]
  SkillExec --> Output["设备输出"]
  NonVerbal --> Output
```

## 模块目录

```text
teach_your_pet/core        共享数据结构和配置
teach_your_pet/compiler    把教学时刻编译成绑定触发器的技能
teach_your_pet/models      模型 provider 和 provider 协议
teach_your_pet/memory      短期记忆和长期记忆存储
teach_your_pet/router      可配置意图路由
teach_your_pet/teaching    场景形成和教学流程
teach_your_pet/responding  已学习场景的回应执行
teach_your_pet/matching    场景匹配和召回判断
teach_your_pet/safety      学习和说话的安全策略
teach_your_pet/engine      交钥匙运行时入口
```

测试按模块拆分在 `tests/test_*.py`。

## 交钥匙模型配置

Teach-Your-Pet 默认提供可直接运行的低延迟 Ark seed mini 配置；如果没有 `ARK_API_KEY` 或没有安装 `openai`，会自动回退到本地启发式逻辑。

每个模块都可以单独配置模型：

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

高级用户也可以直接注入自定义 provider：

```python
sdk = TeachYourPetEngine(
    intent_provider=my_router_model,
    scene_provider=my_scene_formation_model,
    response_provider=my_expression_model,
)
```

Provider 协议刻意保持很小：

- `classify_intent(context) -> dict`
- `refine_scene_plan(context, text) -> dict`
- `render_response(context, scene, skill, text) -> str`

## 快速开始

本地开发安装：

```bash
pip install -e ".[dev,llm]"
```

运行萝卜教学 demo：

```bash
python examples/carrot_demo.py
```

运行测试：

```bash
pytest
```
