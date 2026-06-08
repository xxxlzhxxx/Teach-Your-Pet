from teach_your_pet.core import ContextSnapshot, Event
from teach_your_pet.models import HeuristicIntentProvider


def test_heuristic_intent_detects_object_teaching() -> None:
    context = ContextSnapshot(events=[Event(type="audio.user_speech", payload={"transcript": "这是萝卜"})])
    context.language.transcript = "这是萝卜"

    result = HeuristicIntentProvider().classify_intent(context)

    assert result["intent"] == "teach_object_name"
    assert result["taught_text"] == "萝卜"


def test_heuristic_intent_does_not_treat_question_as_teaching() -> None:
    context = ContextSnapshot(events=[Event(type="audio.user_speech", payload={"transcript": "这是啥"})])
    context.language.transcript = "这是啥"

    result = HeuristicIntentProvider().classify_intent(context)

    assert result["intent"] == "ask_learned_scene"

