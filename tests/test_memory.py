from teach_your_pet import Event
from teach_your_pet.memory import ShortTermMemory


def test_short_term_memory_builds_context_from_events() -> None:
    memory = ShortTermMemory()
    memory.add_event(Event(type="vision.object_detected", confidence=0.9, payload={"label": "carrot"}))
    memory.add_event(Event(type="audio.user_speech", payload={"transcript": "这是萝卜", "speakerId": "user_001"}))

    context = memory.current()

    assert context.language.transcript == "这是萝卜"
    assert context.language.speaker_id == "user_001"
    assert context.foreground_object().label == "carrot"

