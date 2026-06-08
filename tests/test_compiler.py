from teach_your_pet import Event
from teach_your_pet.compiler import DefaultSkillCompiler
from teach_your_pet.memory import ShortTermMemory


def test_compiler_compiles_skill_and_attaches_trigger() -> None:
    memory = ShortTermMemory()
    memory.add_event(Event(type="vision.object_detected", payload={"label": "carrot", "position": "foreground"}))
    memory.add_event(Event(type="audio.user_speech", payload={"transcript": "这是萝卜"}))
    context = memory.current()
    context.language.intent = "teach_object_name"

    artifact = DefaultSkillCompiler().compile(context, "萝卜", taught_by="user_001")

    assert artifact.anchor.modality == "vision"
    assert artifact.anchor.label == "carrot"
    assert artifact.skills[0].type == "speech.say"
    assert artifact.skills[0].payload["text"] == "萝卜"
    assert artifact.recall_policy.require_user_question is True
