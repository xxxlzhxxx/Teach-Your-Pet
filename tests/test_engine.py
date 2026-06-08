from teach_your_pet import (
    ChatModelConfig,
    ConfigurableRouter,
    EngineConfig,
    Event,
    InteractionRoute,
    ModuleModelConfig,
    TeachYourPetEngine,
)


def test_carrot_teach_then_recall() -> None:
    sdk = TeachYourPetEngine(EngineConfig(user_id="user_001"))

    sdk.observe(
        Event(
            type="vision.object_detected",
            confidence=0.9,
            payload={"label": "carrot", "position": "foreground"},
        )
    )
    teach_result = sdk.step(
        Event(
            type="audio.user_speech",
            confidence=0.95,
            payload={"transcript": "这是萝卜", "speakerId": "user_001"},
        )
    )

    assert teach_result["route"] == "teach"
    assert len(sdk.scenes.list()) == 1
    assert teach_result["commands"][0].type == "speaker.speak"

    sdk.feedback("positive")
    recall_result = sdk.step(
        Event(
            type="audio.user_speech",
            confidence=0.95,
            payload={"transcript": "这是啥", "speakerId": "user_001"},
        )
    )

    assert recall_result["route"] == "respond"
    assert recall_result["commands"][0].type == "speaker.speak"
    assert "萝卜" in recall_result["commands"][0].payload["text"]


def test_unknown_scene_returns_non_verbal() -> None:
    sdk = TeachYourPetEngine()

    result = sdk.step(
        Event(
            type="audio.user_speech",
            confidence=0.9,
            payload={"transcript": "这是啥"},
        )
    )

    assert result["route"] == "non_verbal"
    assert result["commands"][0].type == "speaker.sound"


def test_custom_router_signal_can_force_teach() -> None:
    router = ConfigurableRouter()
    router.register_signal("developer_force_teach", lambda context, scenes: 1.0)
    router.config.routes[1].signals.append(type(router.config.routes[1].signals[0])("developer_force_teach", 1.0))

    sdk = TeachYourPetEngine(router=router)
    sdk.observe(Event(type="app.teach_button_pressed"))
    sdk.observe(Event(type="audio.user_speech", payload={"transcript": "抱抱"}))

    route = sdk.route()
    assert route.route in {InteractionRoute.TEACH, InteractionRoute.CONFIRM_TEACH}


def test_each_module_can_use_configured_model_provider() -> None:
    sdk = TeachYourPetEngine(
        EngineConfig(
            models=ModuleModelConfig(
                router=ChatModelConfig(provider="heuristic"),
                teaching=ChatModelConfig(provider="heuristic"),
                respond=ChatModelConfig(provider="heuristic"),
            )
        )
    )

    sdk.observe(Event(type="vision.object_detected", payload={"label": "carrot", "position": "foreground"}))
    result = sdk.step(Event(type="audio.user_speech", payload={"transcript": "这是萝卜"}))

    assert result["route"] == "teach"
    assert len(sdk.scenes.list()) == 1
