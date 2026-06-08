from teach_your_pet import EngineConfig, Event, SceneMemory, Skill
from teach_your_pet.core import RecallPolicy, SceneAnchor
from teach_your_pet.memory import InMemorySceneStore, ShortTermMemory
from teach_your_pet.responding import RespondModule
from teach_your_pet.safety import BasicSafetyPolicy


def test_respond_module_executes_matched_scene_skill() -> None:
    scenes = InMemorySceneStore()
    scene = SceneMemory(
        display_name="萝卜",
        anchor=SceneAnchor(modality="vision", label="carrot"),
        recall_policy=RecallPolicy(require_user_question=True, cooldown_seconds=0),
        skills=[Skill(type="speech.say", payload={"text": "萝卜"}, mastery=0.8)],
        mastery=0.8,
    )
    scenes.add(scene)
    memory = ShortTermMemory()
    memory.add_event(Event(type="vision.object_detected", confidence=0.95, payload={"label": "carrot"}))
    memory.add_event(Event(type="audio.user_speech", payload={"transcript": "这是啥", "intent": "ask_learned_scene"}))
    context = memory.current()
    context.language.intent = "ask_learned_scene"

    decision = RespondModule(scenes, BasicSafetyPolicy(EngineConfig()), EngineConfig()).respond(context)

    assert decision.action == "execute_skill"
    assert decision.commands[0].payload["text"] == "萝卜！"

