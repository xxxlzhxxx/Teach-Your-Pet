from teach_your_pet import EngineConfig, Event
from teach_your_pet.memory import InMemorySceneStore, ShortTermMemory
from teach_your_pet.safety import BasicSafetyPolicy
from teach_your_pet.teaching import TeachingModule


def test_teaching_module_forms_scene_memory() -> None:
    short_term = ShortTermMemory()
    short_term.add_event(Event(type="vision.object_detected", payload={"label": "carrot", "position": "foreground"}))
    short_term.add_event(Event(type="audio.user_speech", payload={"transcript": "这是萝卜"}))
    context = short_term.current()
    context.language.intent = "teach_object_name"
    context.language.taught_text = "萝卜"
    scenes = InMemorySceneStore()

    result = TeachingModule(scenes, short_term, BasicSafetyPolicy(EngineConfig())).teach(context)

    assert result.ok
    assert result.scene_id is not None
    assert scenes.get(result.scene_id).anchor.modality == "vision"

