# Product Design: Teach-Your-Pet

## 1. Product Concept

Teach-Your-Pet is an SDK for AI toys and companion devices.

The core idea is simple:

> The toy does not naturally know how to speak. It starts like a baby or small creature, using only non-verbal sounds. Users gradually teach it what to say in specific scenes, and the toy only speaks human language in scenes it has learned.

This makes speech feel more natural, less intrusive, and more emotionally grounded.

Instead of building a toy that can freely chat from day one, the product creates a growth loop:

1. The toy starts by making simple sounds.
2. The user teaches it words or phrases in real moments.
3. The toy remembers the multimodal context around that teaching moment.
4. When a similar scene appears later, the toy recalls what it learned.
5. If the scene has not been taught, the toy does not improvise human language.

The product is not primarily a chatbot. It is a teachable speech system.

## 2. Core Product Principle

The most important product rule is:

> Only speak human language in learned scenes. In unknown scenes, respond with non-verbal expression.

This rule turns limited capability into a product strength.

If the toy does not know a scene, it can:

- whimper
- hum
- laugh
- make a curious sound
- move its body
- change facial expression
- show lights or animation

If the toy recognizes a learned scene, it can speak the phrase the user taught it.

This creates a clear emotional model for users:

- It is not silent because it is broken.
- It is not dumb because the system failed.
- It simply has not learned that scene yet.
- When it does speak, the speech has a source: the user taught it.

## 3. Product Positioning

Most AI toys try to solve speech by adding a general-purpose AI conversation layer. That often creates awkwardness because the device does not know when speech is appropriate.

Teach-Your-Pet solves a different problem:

> Let users teach a device when to speak, what to say, and what kind of scene the speech belongs to.

The SDK is designed for:

- AI toys
- desktop pets
- companion robots
- children's devices
- elder companion devices
- emotionally expressive hardware
- app-connected physical characters

The SDK's value is not that the toy can say anything. Its value is that the toy says things with memory, timing, and user ownership.

## 4. The Baby-Learning Model

The toy's speech ability should grow in stages.

### L0: Non-Verbal

The toy cannot speak human language. It only makes expressive sounds.

Example:

```text
User shows an unknown object.
Toy: "wu?"
```

### L1: Repeat What Was Taught

The user teaches a word or phrase. The toy repeats it.

Example:

```text
User: "This is a carrot."
Toy: "wu... carrot?"
```

### L2: Recognize Learned Scene

The toy can recall a taught word when a similar scene appears.

Example:

```text
User shows the carrot again.
User: "What is this?"
Toy: "Carrot!"
```

### L3: Slight Variation

The toy can add safe, small variations around the taught phrase.

Example:

```text
"Carrot!"
"This is carrot!"
"You taught me carrot!"
```

### L4: Combine Learned Memories

The toy can combine several learned words or phrases, but still only from user-taught material.

Example:

```text
The toy has learned "carrot" and "I like this".
Toy: "I like carrot."
```

### L5: Controlled AI Expansion

GPT or another LLM may help generate richer speech, but only inside learned or explicitly allowed scenes.

The model should act as an interpreter and controlled extender, not as the owner of the toy's personality.

## 5. What Is a Scene?

A scene is not a hardcoded trigger. It is a generalized combination of multimodal inputs and memory.

In this product, a scene means:

> A learned state formed from multimodal context, user teaching, and future similarity matching.

A scene may include:

- visual input: object, face, color, shape, distance
- audio input: user voice, tone, environment sound
- language input: what the user said and the intent behind it
- touch input: patting, holding, squeezing, tapping
- motion input: picked up, shaken, placed down
- time input: morning, night, interval since last interaction
- relationship memory: who taught it, how often it was corrected, how familiar the scene is

Different scenes have different modality weights.

For object naming, vision and language matter most.

For bedtime, time, quietness, holding, and user speech matter more.

For head patting, touch may be the primary anchor.

## 6. Scene Anchor

Each learned scene should have a primary anchor.

The anchor is the strongest signal used to recall the scene later.

Examples:

| Scene | Primary Anchor | Supporting Signals |
| --- | --- | --- |
| User teaches "carrot" | Vision object | User says "this is...", object shown close to camera |
| User teaches "good night" | Time and language | Quiet room, held by user, bedtime phrase |
| User teaches "so comfy" | Touch | Head pat, close contact, positive tone |
| User teaches "welcome home" | User presence | Door event, voice, long absence |

The anchor prevents the system from treating all inputs equally.

## 7. Example: Carrot Learning Flow

### First Teaching Moment

The user holds a carrot in front of the toy and says:

```text
"This is a carrot."
```

The SDK observes:

- a visible object is close to the camera
- the user is speaking
- the language intent is object naming
- the taught phrase is "carrot"
- the user is actively showing something

The SDK creates a learned scene:

```json
{
  "sceneId": "scene_carrot_001",
  "type": "object_naming",
  "anchor": {
    "modality": "vision",
    "label": "carrot",
    "objectEmbedding": "<vision-embedding>"
  },
  "teaching": {
    "intent": "teach_name",
    "taughtText": "carrot"
  },
  "weights": {
    "languageIntent": 0.4,
    "visionObject": 0.4,
    "interactionGesture": 0.1,
    "speakerIdentity": 0.05,
    "time": 0.05
  },
  "mastery": 0.2,
  "responses": ["carrot"]
}
```

### Later Recall

The user shows the carrot again and asks:

```text
"What is this?"
```

The SDK observes:

- the current visual object is similar to the learned carrot anchor
- the user intent is a question
- the user is showing an object

The SDK matches the current context to `scene_carrot_001` and responds:

```text
"Carrot!"
```

If confidence is low, the toy can respond:

```text
"wu... carrot?"
```

If no learned scene matches, the toy should not guess. It should only make a curious non-verbal sound.

## 8. High-Level Architecture

The SDK can be described in ten internal layers:

```text
1. Shallow Event / Wake Layer
2. Multimodal Context Snapshot Layer
3. Scene Formation Layer
4. User Teaching Layer
5. Scene Memory Layer
6. Scene Matching Layer
7. Speech Decision Layer
8. Safety and Permission Layer
9. Expression Layer
10. Feedback and Correction Layer
```

For external developers, these layers can be simplified into five modules:

```text
Observe
Teach
Remember
Decide
Express
```

### 8.1 Internal Architecture Diagram

```mermaid
flowchart TD
  Device["Device Sensors\nmic, camera, touch, motion, time"] --> Wake["1. Shallow Event / Wake\nnotice something changed"]
  Wake --> Snapshot["2. Context Snapshot\nmultimodal state at this moment"]

  Snapshot --> Intent["Language Intent\nteach, ask, correct, casual"]
  Snapshot --> SceneFormation["3. Scene Formation\nfind anchor + supporting signals"]

  Intent --> Teaching["4. User Teaching\nextract taught phrase"]
  SceneFormation --> Teaching
  Teaching --> SafetyTeach["8a. Safety Check: Learn\ncan this be taught?"]
  SafetyTeach -->|allowed| Memory["5. Scene Memory\nlearned scene store"]
  SafetyTeach -->|blocked| Refusal["Expression\nnon-verbal or gentle refusal"]

  Snapshot --> Matching["6. Scene Matching\ncompare current context to learned scenes"]
  Memory --> Matching
  Matching --> Decision["7. Speech Decision\nshould it speak now?"]
  Decision --> SafetySpeak["8b. Safety Check: Speak\ncan this be said here?"]
  SafetySpeak --> Expression["9. Expression\nspeech or non-verbal output"]
  Expression --> DeviceOutput["Device Output\nspeaker, face, lights, motion"]

  DeviceOutput --> Feedback["10. Feedback & Correction\npraise, wrong, delete, mute"]
  Feedback --> Memory
```

### 8.2 Product State Diagram

```mermaid
stateDiagram-v2
  [*] --> NonVerbal: no learned scene
  NonVerbal --> Teaching: user teaches in moment
  Teaching --> HesitantSpeech: first repeat
  HesitantSpeech --> LearnedScene: positive feedback
  HesitantSpeech --> Correction: negative feedback
  Correction --> Teaching: update phrase or anchor
  LearnedScene --> ConfidentSpeech: similar scene + high confidence
  LearnedScene --> HesitantSpeech: similar scene + low confidence
  LearnedScene --> NonVerbal: unknown scene
  ConfidentSpeech --> LearnedScene: feedback updates mastery
```

### 8.3 External Integration Boundary

```mermaid
flowchart LR
  App["Toy App\nparent controls, teaching UI"] --> SDK["Teachable Speech SDK"]
  Firmware["Toy Firmware\nsensor drivers, output drivers"] --> SDK
  Cloud["Optional Cloud\nASR, vision, LLM, sync"] --> SDK

  SDK --> Store["Local Scene Memory\nprivacy-first learned scenes"]
  SDK --> Output["Expression Command\nsay, sound, face, light, motion"]

  subgraph SDK["Teachable Speech SDK"]
    Observe["observe()"]
    Teach["teach()"]
    Decide["decide()"]
    Express["express()"]
    FeedbackApi["feedback()"]
    Policy["policy + safety"]
  end
```

## 9. Layer Details

### 9.1 Shallow Event / Wake Layer

This layer should stay simple.

It does not decide what the scene means. It only wakes the system when something interesting may be happening.

Wake signals include:

- user speaks
- object appears close to camera
- toy is picked up
- toy is touched
- user approaches
- device is moved
- time-based check occurs

The wake layer should answer:

```text
Should the toy pay attention now?
```

It should not answer:

```text
What should the toy say?
```

### 9.2 Multimodal Context Snapshot Layer

When awakened, the SDK captures a snapshot of the current context.

The snapshot may include:

- recent low-level events
- current visual features
- current audio features
- recognized user speech
- language intent
- touch state
- motion state
- time of day
- nearby user identity
- recent interaction history

This snapshot becomes the raw material for scene learning and scene matching.

### 9.3 Scene Formation Layer

This layer decides whether the current context should form a new scene memory.

It identifies:

- whether the user is teaching
- what the user is teaching
- what the primary scene anchor is
- which signals are supporting context
- how this scene should be recalled later

Example:

```text
User says: "This is a carrot."
Scene Formation infers:
- Teaching intent: object naming
- Primary anchor: visual object
- Response: "carrot"
- Future recall: similar object + question/showing gesture
```

### 9.4 User Teaching Layer

This layer captures direct user instruction.

Early product teaching patterns can be:

```text
Seeing X -> say Y
Hearing X -> say Y
Feeling X -> say Y
Being in moment X -> say Y
```

The user experience should not feel like rule configuration. It should feel like teaching a small being.

Example:

```text
User: "Learn this. When I pat your head, say 'so comfy'."
Toy: "wu... so comfy?"
User: "Yes."
Toy: "so comfy!"
```

### 9.5 Scene Memory Layer

This is the core asset of the SDK.

The system stores learned scene memories, not just trigger-response rules.

A scene memory should include:

- scene id
- primary anchor
- supporting context
- taught phrase
- who taught it
- when it was taught
- confidence
- mastery
- usage count
- positive feedback
- negative feedback
- last used time
- safety status
- privacy scope

### 9.6 Scene Matching Layer

When a new context snapshot arrives, the SDK compares it with learned scenes.

The matcher answers:

```text
Does the current context resemble a learned scene?
```

It should return:

- matched scene id
- confidence
- matched features
- missing features
- whether the match is strong enough for speech

If no learned scene matches, the output should be non-verbal.

### 9.7 Speech Decision Layer

This layer decides whether the toy should speak now.

Even if a scene matches, speech may still be inappropriate.

Decision factors include:

- match confidence
- recency of last speech
- cooldown
- user engagement
- time of day
- repetition limits
- active mode
- whether the user asked a question
- whether the toy is allowed to speak proactively

The decision layer should prevent annoying behavior.

### 9.8 Safety and Permission Layer

Safety should run during both teaching and speaking.

During teaching, the SDK checks whether the toy is allowed to learn the phrase.

During speaking, the SDK checks whether the toy is allowed to say the phrase in the current context.

Safety concerns include:

- profanity
- adult content
- self-harm
- violence
- dangerous instructions
- private information
- insults targeted at people
- unauthorized teaching by strangers
- parent/guardian controls
- child-safe behavior

If the toy refuses to learn something, it should do so in character.

Example:

```text
"wu... I cannot learn that."
```

### 9.9 Expression Layer

Expression is broader than speech.

The toy can express through:

- human language
- non-verbal sounds
- facial animation
- body motion
- light
- vibration
- app UI

The expression layer chooses the right output mode.

Default behavior:

```text
Unknown scene -> non-verbal expression
Learned scene -> user-taught speech
Low confidence learned scene -> hesitant speech
High confidence learned scene -> clear speech
```

### 9.10 Feedback and Correction Layer

Users must be able to correct the toy.

Feedback types include:

- positive: "yes", "good job"
- negative: "no", "wrong"
- correction: "not carrot, radish"
- mute: "do not say this again"
- scope change: "only say this to me"
- delete: "forget this"

Feedback updates:

- scene confidence
- mastery
- response phrase
- anchor strength
- allowed audience
- future trigger probability

This layer creates the feeling that the toy is learning, not merely executing commands.

## 10. Learned-Only Speech Policy

The default SDK policy should be:

```text
Human language is allowed only when:
1. The user is actively teaching, or
2. The current scene matches a learned scene, or
3. The developer has explicitly allowed a system scene.
```

Otherwise, the toy should use non-verbal output.

Example decision:

```ts
if (!matchedLearnedScene && !isTeaching && !isSystemAllowedScene) {
  return {
    mode: "non_verbal",
    sound: "curious"
  };
}
```

This policy reduces awkward speech and makes the toy's language feel earned.

## 11. External SDK Interface

The external API should be small. Developers should not need to understand all internal layers to build with the SDK.

The minimal public surface is:

```ts
const sdk = new TeachYourPetEngine(config);

sdk.observe(event);
sdk.teach(input);
sdk.decide(options);
sdk.express(decision);
sdk.feedback(input);
```

The SDK can also expose scene memory management for apps:

```ts
sdk.scenes.list();
sdk.scenes.get(sceneId);
sdk.scenes.update(sceneId, patch);
sdk.scenes.delete(sceneId);
```

### 11.1 Initialization

```ts
const sdk = new TeachYourPetEngine({
  deviceId: "toy_001",
  userId: "user_001",
  locale: "en-US",
  speechPolicy: "learned_only",
  storage: {
    type: "local_first"
  },
  safety: {
    childMode: true,
    allowStrangerTeaching: false
  },
  expression: {
    defaultUnknownScene: {
      mode: "non_verbal",
      sound: "curious"
    }
  }
});
```

### 11.2 Observe

`observe()` sends shallow events or processed perception results into the SDK.

```ts
sdk.observe({
  type: "vision.object_detected",
  timestamp: Date.now(),
  confidence: 0.86,
  payload: {
    label: "carrot",
    embedding: "<vision-embedding>"
  }
});
```

Common event types:

```ts
type EventType =
  | "audio.user_speech"
  | "audio.keyword_detected"
  | "vision.object_detected"
  | "vision.face_detected"
  | "touch.head_pat"
  | "touch.squeeze"
  | "motion.picked_up"
  | "motion.shaken"
  | "proximity.user_nearby"
  | "time.tick"
  | "app.teach_button_pressed";
```

### 11.3 Capture Context

Most developers should not manually build full context. The SDK should maintain a rolling context window from recent `observe()` calls.

For debugging or advanced integrations:

```ts
const context = sdk.context.current();
```

Example context:

```ts
{
  id: "ctx_001",
  timestamp: 1780915200000,
  events: ["vision.object_detected", "audio.user_speech"],
  language: {
    transcript: "this is a carrot",
    intent: "teach_object_name",
    confidence: 0.91
  },
  vision: {
    objects: [
      {
        label: "carrot",
        confidence: 0.86,
        embedding: "<vision-embedding>"
      }
    ]
  },
  interaction: {
    userPresent: true,
    showingObject: true
  }
}
```

### 11.4 Teach

`teach()` creates or updates a learned scene from the current moment.

```ts
sdk.teach({
  contextId: "ctx_001",
  text: "carrot",
  intent: "object_naming"
});
```

More explicit form:

```ts
sdk.teach({
  text: "so comfy",
  triggerHint: {
    modality: "touch",
    type: "touch.head_pat"
  },
  scope: {
    audience: "household",
    taughtBy: "user_001"
  }
});
```

Teach result:

```ts
{
  ok: true,
  sceneId: "scene_carrot_001",
  learned: true,
  firstExpression: {
    mode: "speech",
    text: "wu... carrot?"
  }
}
```

Blocked teach result:

```ts
{
  ok: false,
  reason: "safety_blocked",
  expression: {
    mode: "non_verbal",
    sound: "refuse_soft"
  }
}
```

### 11.5 Decide

`decide()` asks the SDK what the toy should do now.

```ts
const decision = await sdk.decide(currentContext);
```

Example result:

```ts
{
  shouldSpeak: true,
  mode: "speech",
  sceneId: "scene_carrot_001",
  text: "carrot!",
  confidence: 0.84,
  source: "user_taught_scene"
}
```

Unknown scene result:

```ts
{
  shouldSpeak: false,
  mode: "non_verbal",
  sound: "curious",
  reason: "no_learned_scene_match"
}
```

Low confidence learned scene:

```ts
{
  shouldSpeak: true,
  mode: "speech",
  sceneId: "scene_carrot_001",
  text: "wu... carrot?",
  confidence: 0.58,
  source: "user_taught_scene",
  style: "hesitant"
}
```

### 11.6 Express

`express()` converts a decision into output commands that firmware can execute.

```ts
const commands = sdk.express(decision);
```

Example commands:

```ts
[
  {
    type: "speaker.speak",
    text: "carrot!",
    voice: "default_cute"
  },
  {
    type: "face.expression",
    expression: "happy"
  }
]
```

Unknown scene commands:

```ts
[
  {
    type: "speaker.sound",
    sound: "curious_wu"
  },
  {
    type: "face.expression",
    expression: "curious"
  }
]
```

### 11.7 Feedback

`feedback()` updates scene memory after the toy responds.

```ts
sdk.feedback({
  decisionId: "decision_001",
  type: "correction",
  correctedText: "radish"
});
```

Feedback types:

```ts
type FeedbackType =
  | "positive"
  | "negative"
  | "correction"
  | "mute"
  | "delete"
  | "scope_change";
```

### 11.8 Scene Memory Management

Apps need a way to show what the toy has learned.

```ts
const scenes = await sdk.scenes.list();
```

Example scene summary:

```ts
{
  id: "scene_carrot_001",
  type: "object_naming",
  displayName: "carrot",
  anchor: {
    modality: "vision",
    label: "carrot"
  },
  responses: ["carrot"],
  mastery: 0.64,
  usageCount: 12,
  lastUsedAt: "2026-06-08T12:30:00Z"
}
```

Update a learned scene:

```ts
await sdk.scenes.update("scene_carrot_001", {
  responses: ["carrot", "this is carrot"],
  cooldownMs: 30000
});
```

Delete or forget:

```ts
await sdk.scenes.delete("scene_carrot_001");
```

### 11.9 Suggested Event Loop

The typical device integration loop:

```ts
device.onSensorEvent(async (event) => {
  sdk.observe(event);

  const decision = await sdk.decide();
  const commands = sdk.express(decision);

  await device.run(commands);
});
```

Teaching can happen through voice or app UI:

```ts
app.onTeach(async ({ text }) => {
  const result = await sdk.teach({ text });
  const commands = sdk.express(result.firstExpression);

  await device.run(commands);
});
```

## 12. MVP Scope

The first version should be intentionally simple.

### MVP Inputs

- microphone speech input
- simple language intent detection
- camera object snapshot or developer-provided vision label
- touch event
- motion event
- time of day

### MVP Teaching Modes

- teach object name
- teach touch response
- teach bedtime or greeting phrase

### MVP Expression Modes

- non-verbal sound
- exact taught phrase
- hesitant repeat
- confident repeat

### MVP Memory Fields

- scene id
- anchor type
- anchor value or embedding
- taught text
- context snapshot
- mastery
- confidence
- last used time
- usage count

### MVP Decision Rules

- only speak if a learned scene matches
- do not repeat too often
- use hesitant speech when confidence is low
- use non-verbal sound when no match exists
- allow user correction

## 13. Product Experience Principles

1. Do not make the user configure rules.

The user should teach naturally through speech and interaction.

2. Do not let the toy speak too much.

Silence and non-verbal expression are part of the product experience.

3. Do not make GPT the toy's personality owner.

LLMs can help interpret, structure, and lightly vary learned speech. They should not freely generate speech in unknown scenes.

4. Make learning visible.

The toy should show growth through hesitation, correction, mastery, and recall.

5. Make user teaching the core asset.

The most valuable data is not generic conversation. It is the user's scene-language memory.

## 14. One-Sentence Product Definition

Teach-Your-Pet lets users teach a toy what to say inside real-life multimodal moments, so the toy gradually grows from non-verbal expression into personalized, scene-aware speech.
