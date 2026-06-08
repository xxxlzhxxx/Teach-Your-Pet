import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from teach_your_pet import EngineConfig, Event, TeachYourPetEngine


def main() -> None:
    sdk = TeachYourPetEngine(EngineConfig(user_id="user_001"))

    sdk.observe(
        Event(
            type="vision.object_detected",
            confidence=0.9,
            payload={"label": "carrot", "position": "foreground"},
        )
    )
    teach_step = sdk.step(
        Event(
            type="audio.user_speech",
            confidence=0.95,
            payload={"transcript": "这是萝卜", "speakerId": "user_001"},
        )
    )
    print("teach:", teach_step["route"], teach_step["commands"])

    sdk.feedback("positive")

    recall_step = sdk.step(
        Event(
            type="audio.user_speech",
            confidence=0.9,
            payload={"transcript": "这是啥", "speakerId": "user_001"},
        )
    )
    print("respond:", recall_step["route"], recall_step["commands"])


if __name__ == "__main__":
    main()
