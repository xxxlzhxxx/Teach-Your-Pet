from teach_your_pet import ConfigurableRouter, Event, InteractionRoute
from teach_your_pet.memory import InMemorySceneStore, ShortTermMemory


def test_router_routes_object_naming_to_teach() -> None:
    memory = ShortTermMemory()
    memory.add_event(Event(type="vision.object_detected", payload={"label": "carrot", "position": "foreground"}))
    memory.add_event(Event(type="audio.user_speech", payload={"transcript": "这是萝卜"}))

    decision = ConfigurableRouter().route(memory.current(), InMemorySceneStore())

    assert decision.route == InteractionRoute.TEACH
    assert "object_naming_pattern" in decision.reasons


def test_custom_router_signal_can_force_teach() -> None:
    router = ConfigurableRouter()
    signal_type = type(router.config.routes[1].signals[0])
    router.register_signal("developer_force_teach", lambda context, scenes: 1.0)
    router.config.routes[1].signals.append(signal_type("developer_force_teach", 1.0))

    memory = ShortTermMemory()
    memory.add_event(Event(type="app.teach_button_pressed"))
    memory.add_event(Event(type="audio.user_speech", payload={"transcript": "抱抱"}))

    route = router.route(memory.current(), InMemorySceneStore())

    assert route.route in {InteractionRoute.TEACH, InteractionRoute.CONFIRM_TEACH}

