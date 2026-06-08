# Teach-Your-Pet 架构设计

## 1. 核心产品逻辑

Teach-Your-Pet 的核心不是让玩具一开始就像聊天机器人一样说话，而是让玩具像宝宝一样，从只会发出非语言声音开始，被用户逐渐教会说话。

默认产品规则：

> 只有在用户教过的场景里，玩具才说人话；没有学过的场景，只用声音、表情、动作、灯光等非语言方式回应。

这样可以避免 AI 玩具常见的尴尬感：在错误时机自作聪明地说话。

系统要解决的核心问题是：

```text
用户在某个真实时刻教了玩具一句话。
系统把这个时刻的多模态上下文沉淀成一个可召回的场景。
未来遇到相似场景时，玩具执行用户教过的反应。
```

## 2. 六层主架构

```mermaid
flowchart TD
  Input["多模态输入\n视觉 / 听觉 / 触觉 / 动作 / 时间"] --> Perception["1. 感知层\n结构化输入"]
  Perception --> STM["6. 短期记忆\n会话上下文 / 最近事件窗口"]
  STM --> Router["2. Router 意图路由层\nTeach / Respond / Correct / Ignore 打分"]
  Router -->|Teach| Teaching["3. 教学模块\n场景形成 / 技能绑定"]
  Router -->|Respond| Respond["4. Respond 模块\n记忆召回 / 技能选择"]
  Router -->|Correct| Correction["纠正路径\n更新已有记忆"]
  Router -->|Ignore| NonVerbal["非语言回应\n呜呜 / 表情 / 动作 / 灯光"]

  Teaching --> LTM["5. 长期记忆\n场景 -> Skills"]
  Correction --> LTM
  LTM --> Router
  LTM --> Respond
  STM --> Teaching
  STM --> Respond

  Respond --> SkillExec["技能执行\n说话 / 声音 / 表情 / 动作 / 灯光"]
  SkillExec --> Output["设备输出"]
  NonVerbal --> Output
```

这 6 层是对外最容易理解的产品架构。内部实现可以继续拆成更细的模块，例如安全检查、场景匹配、表达生成、反馈更新等。

## 3. 1. 感知层 Perception

感知层负责接入多模态输入，并将不同硬件信号转成统一的结构化事件。

它不判断用户是不是在教学，也不决定玩具要不要说话。

它只回答：

```text
现在发生了什么？
```

可以接入的模态包括：

- 视觉：物体、人脸、距离、颜色、形状、画面 embedding
- 听觉：用户语音、环境音、音量、说话人、情绪语气
- 语言：ASR 文本、语言意图、关键词
- 触觉：摸头、拍打、抱起、挤压、长按
- 动作：移动、摇晃、放下、静止
- 时间：早晚、间隔、节律
- App 事件：用户点击教学按钮、家长设置、设备状态

结构化事件示例：

```ts
{
  type: "vision.object_detected",
  timestamp: 1780915200000,
  confidence: 0.86,
  payload: {
    label: "carrot",
    embedding: "<vision-embedding>",
    position: "foreground"
  }
}
```

语音事件示例：

```ts
{
  type: "audio.user_speech",
  timestamp: 1780915201000,
  confidence: 0.93,
  payload: {
    transcript: "这是萝卜",
    speakerId: "user_001"
  }
}
```

## 4. 6. 短期记忆 Short-Term Memory

短期记忆维护当前交互上下文。

它不是永久记忆，有容量和时间上限。太早的信息会被忘掉。

短期记忆主要包含：

- 最近 N 秒的事件窗口
- 最近用户说过的话
- 最近玩具说过的话
- 当前是否处于教学确认状态
- 当前是否刚被纠正
- 当前可见物体或人物
- 最近命中过的长期场景
- 当前会话里的指代关系

例如：

```text
用户：这是萝卜。
玩具：呜...萝卜？
用户：对。
```

系统需要通过短期记忆知道，“对”是在确认刚才的“萝卜”教学。

短期记忆可以分成两类：

```text
Rolling Context：最近几十秒的事件和状态
Session State：当前交互状态，例如 teaching_pending_confirmation
```

短期记忆会被 Router、教学模块和 Respond 模块共同使用。

## 5. 2. Router 意图路由层

Router 是系统调度中心。

它基于当前结构化输入、短期记忆、长期记忆和设备状态进行打分，判断当前交互应该进入哪个路径。

Router 不直接生成内容，它只回答：

```text
当前应该进入 Teach、Respond、Correct、Ignore，还是非语言回应？
```

Router 输出示例：

```ts
{
  route: "teach",
  confidence: 0.86,
  scores: {
    teach: 0.86,
    respond: 0.31,
    correct: 0.04,
    ignore: 0.12
  },
  reasons: [
    "object_naming_pattern",
    "foreground_object_present",
    "user_showing_object"
  ]
}
```

### Teach 打分

Teach 的核心问题是：

```text
用户是否正在建立一个新的 场景 -> 反应 映射？
```

Teach 相关信号：

- 用户说“学这个”“记住这个”“我教你”
- 用户说“这是 X”“这个叫 X”
- 用户说“以后看到 X 说 Y”
- 用户说“摸你头的时候说 Y”
- 当前存在明确可绑定对象、动作或场景
- 用户把物体放到玩具面前
- 用户重复同一个词
- App 进入教学模式

### Respond 打分

Respond 的核心问题是：

```text
用户是否期待玩具现在回应？
```

Respond 相关信号：

- 用户问“这是什么”“你还记得吗”
- 当前上下文命中长期记忆中的已学习场景
- 用户正在看向或靠近玩具
- 刚刚发生过互动
- 当前不在冷却期
- 用户语音不是背景聊天

### Correct 打分

Correct 的核心问题是：

```text
用户是否正在纠正玩具刚才的反应？
```

Correct 相关信号：

- 用户说“不是 X，是 Y”
- 用户说“不对”
- 用户说“不要这样说”
- 用户说“以后别说这个”
- 用户说“忘掉这个”
- 用户刚刚听到玩具输出

### 可配置路由策略

SDK 应该允许开发者配置不同 route 的信号权重和阈值。

示例：

```ts
const sdk = new TeachYourPetEngine({
  router: {
    routes: [
      {
        name: "teach",
        threshold: 0.75,
        signals: [
          { id: "explicit_teach_phrase", weight: 0.35 },
          { id: "object_naming_pattern", weight: 0.25 },
          { id: "foreground_object", weight: 0.25 },
          { id: "showing_gesture", weight: 0.15 }
        ]
      },
      {
        name: "respond",
        threshold: 0.65,
        signals: [
          { id: "question_to_toy", weight: 0.30 },
          { id: "matched_learned_scene", weight: 0.40 },
          { id: "user_attention_to_toy", weight: 0.15 },
          { id: "cooldown_clear", weight: 0.15 }
        ]
      }
    ]
  }
});
```

不同玩具可以使用不同策略：

- 儿童学习玩具：Teach 阈值更低，更容易学
- 陪伴机器人：Respond 阈值更高，更少主动打扰
- 桌面宠物：未知场景更多用非语言回应
- 认知教育玩具：视觉对象命名权重更高

## 6. 3. 教学模块 Teaching

教学模块负责把当前真实时刻变成可复用的长期记忆。

它的目标不是简单保存一句话，而是形成：

```text
场景 -> 技能
```

例如：

```text
看到这个萝卜 + 用户问这是什么 -> 说“萝卜”
```

教学模块需要做几件事：

1. 判断教学类型
2. 找到场景主锚点
3. 提取用户教的话
4. 记录当前多模态上下文
5. 生成或更新长期记忆
6. 给玩具一个即时反馈

### 异步场景形成

教学当下不一定要完成所有建模。

可以分成实时和异步两步：

```text
实时：保存教学样本，玩具复读或试探确认
异步：生成 scene anchor、embedding、权重、召回策略、skills
```

例子：

```text
用户：这是萝卜。
玩具：呜...萝卜？
用户：对。
```

后台异步形成：

```ts
{
  sceneId: "scene_carrot_001",
  type: "object_naming",
  anchor: {
    modality: "vision",
    label: "carrot",
    embedding: "<vision-embedding>"
  },
  recallPolicy: {
    requireUserQuestion: true,
    minConfidence: 0.72
  },
  skills: [
    {
      type: "speech.say",
      text: "萝卜",
      mastery: 0.2
    }
  ]
}
```

## 7. 4. Respond 模块

Respond 模块不等于自由聊天。

它的核心是：

```text
根据当前上下文 + 短期记忆 + 长期记忆，判断是否执行某个已学 skill。
```

如果命中已学习场景：

```ts
{
  action: "execute_skill",
  sceneId: "scene_carrot_001",
  skillId: "skill_say_carrot",
  confidence: 0.84
}
```

如果没有命中：

```ts
{
  action: "non_verbal",
  sound: "curious_wu",
  reason: "no_learned_scene_match"
}
```

Respond 模块需要考虑：

- 当前上下文是否匹配长期记忆
- 匹配置信度是否足够
- 用户是否期待回应
- 是否刚刚说过同一句
- 当前是否在冷却期
- 是否允许主动说话
- 是否通过安全检查

## 8. 5. 长期记忆 Long-Term Memory

长期记忆是 SDK 的核心资产。

它保存的不是简单的 trigger-response，而是：

```text
场景 -> 反应执行 skills
```

长期记忆示例：

```ts
{
  sceneId: "scene_carrot_001",
  displayName: "萝卜",
  sceneAnchor: {
    modality: "vision",
    label: "carrot",
    embedding: "<vision-embedding>"
  },
  supportingSignals: {
    languageIntent: ["ask_object_name", "teach_object_name"],
    interactionGesture: ["showing_object"]
  },
  recallPolicy: {
    minConfidence: 0.72,
    requireUserQuestion: true,
    cooldownMs: 30000
  },
  skills: [
    {
      id: "skill_say_carrot",
      type: "speech.say",
      text: "萝卜",
      mastery: 0.64
    },
    {
      id: "skill_face_happy",
      type: "face.expression",
      value: "happy"
    }
  ],
  stats: {
    usageCount: 12,
    positiveFeedback: 8,
    negativeFeedback: 1,
    lastUsedAt: "2026-06-08T12:30:00Z"
  }
}
```

Skills 不只包含话术，也可以包含：

- 说一句话
- 播放一个声音
- 做一个表情
- 执行动作
- 亮灯
- 振动
- 调用设备能力

这个抽象让 SDK 将来可以支持更多形态的玩具和机器人。

## 9. 数据流：萝卜教学与召回

```mermaid
sequenceDiagram
  participant User as 用户
  participant Toy as 玩具
  participant P as 感知层
  participant STM as 短期记忆
  participant R as Router
  participant T as 教学模块
  participant LTM as 长期记忆
  participant Resp as Respond 模块

  User->>Toy: 拿萝卜到面前，说“这是萝卜”
  Toy->>P: 摄像头 + 麦克风输入
  P->>STM: 写入结构化上下文
  STM->>R: 提供最近事件和语音
  R->>T: route = teach
  T->>Toy: 即时反馈：“呜...萝卜？”
  User->>Toy: 对
  T->>LTM: 异步写入 scene_carrot_001

  User->>Toy: 再次拿萝卜，问“这是啥？”
  Toy->>P: 摄像头 + 麦克风输入
  P->>STM: 更新上下文
  STM->>R: 提供当前上下文
  LTM->>R: 提供已学习场景匹配
  R->>Resp: route = respond
  Resp->>LTM: 召回 scene_carrot_001
  Resp->>Toy: 执行 skill_say_carrot：“萝卜！”
```

## 10. 对外 SDK 接口

对外接口应该尽量小，但允许高级开发者自定义 Router。

### 交钥匙模型配置

Teach-Your-Pet 默认提供可直接运行的模型配置：Router、Teaching、Respond 都可以使用低延迟 seed mini，也可以在没有模型环境时回退到本地启发式逻辑。

更重要的是，每个模块都可以单独配置模型：

```ts
EngineConfig({
  models: {
    router: {
      provider: "ark",
      model: "ep-20260224155825-66kc4",
      timeout: 1.5
    },
    teaching: {
      provider: "ark",
      model: "ep-20260224155825-66kc4",
      timeout: 3.0
    },
    respond: {
      provider: "heuristic"
    }
  }
})
```

模块分工：

- Router 模型：判断 Teach / Respond / Correct / Ignore
- Teaching 模型：把教学时刻整理成场景计划，例如 anchor、召回策略、scene type
- Respond 模型：在已学习话术内做轻微表达变化
- Safety 模型：后续可用于更复杂的学习和输出安全判断

高级开发者可以不用内置模型，直接注入自定义 provider：

```ts
TeachYourPetEngine({
  intentProvider,
  sceneProvider,
  responseProvider
})
```

### 初始化

```ts
const sdk = new TeachYourPetEngine({
  deviceId: "toy_001",
  userId: "user_001",
  locale: "zh-CN",
  speechPolicy: "learned_only",
  storage: {
    type: "local_first"
  },
  safety: {
    childMode: true,
    allowStrangerTeaching: false
  },
  router: {
    teachThreshold: 0.75,
    respondThreshold: 0.65
  }
});
```

### 输入感知事件

```ts
sdk.observe({
  type: "vision.object_detected",
  confidence: 0.86,
  payload: {
    label: "carrot",
    embedding: "<vision-embedding>"
  }
});
```

### 路由当前上下文

```ts
const route = await sdk.route();
```

返回：

```ts
{
  route: "teach",
  confidence: 0.86,
  scores: {
    teach: 0.86,
    respond: 0.31,
    correct: 0.04,
    ignore: 0.12
  }
}
```

### 教学

```ts
const result = await sdk.teach({
  text: "萝卜"
});
```

返回：

```ts
{
  ok: true,
  sceneId: "scene_carrot_001",
  firstExpression: {
    mode: "speech",
    text: "呜...萝卜？"
  }
}
```

### 回应

```ts
const decision = await sdk.respond();
```

返回：

```ts
{
  action: "execute_skill",
  sceneId: "scene_carrot_001",
  skillId: "skill_say_carrot",
  output: {
    mode: "speech",
    text: "萝卜！"
  }
}
```

未知场景返回：

```ts
{
  action: "non_verbal",
  output: {
    mode: "sound",
    sound: "curious_wu"
  },
  reason: "no_learned_scene_match"
}
```

### 一步式接口

为了方便设备集成，也可以提供 `step()`。

```ts
const result = await sdk.step(event);
```

`step()` 内部完成：

```text
observe -> update short-term memory -> route -> teach/respond/non-verbal -> output
```

返回：

```ts
{
  route: "respond",
  output: {
    mode: "speech",
    text: "萝卜！"
  },
  commands: [
    {
      type: "speaker.speak",
      text: "萝卜！"
    },
    {
      type: "face.expression",
      value: "happy"
    }
  ]
}
```

### 反馈与纠正

```ts
await sdk.feedback({
  type: "correction",
  correctedText: "白萝卜"
});
```

反馈类型：

```ts
type FeedbackType =
  | "positive"
  | "negative"
  | "correction"
  | "mute"
  | "delete"
  | "scope_change";
```

### 长期记忆管理

```ts
const scenes = await sdk.scenes.list();
```

```ts
await sdk.scenes.update("scene_carrot_001", {
  responses: ["萝卜", "这是萝卜"],
  recallPolicy: {
    cooldownMs: 30000
  }
});
```

```ts
await sdk.scenes.delete("scene_carrot_001");
```

## 11. 总结

当前架构可以概括为：

```text
感知层把世界变成结构化输入；
短期记忆维护当前上下文；
Router 基于输入、短期记忆和长期记忆做意图分发；
教学模块把教学时刻异步固化成场景；
长期记忆保存 场景 -> Skills 的映射；
Respond 模块在已学场景中选择并执行技能；
未知场景只做非语言表达。
```

这套架构的关键不是让玩具“什么都会说”，而是让玩具“只在有来源的场景里说话”。用户教过的话，会变成玩具自己的成长记忆。
