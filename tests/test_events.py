"""Tests de l'EventBus."""
from core.events import EventBus, Events


def test_emit_passes_payload() -> None:
    bus, received = EventBus(), []
    bus.subscribe(Events.HIT, lambda **kw: received.append(kw))
    bus.emit(Events.HIT, pos=(10, 20), color=(1, 2, 3))
    assert received == [{"pos": (10, 20), "color": (1, 2, 3)}]


def test_multiple_handlers_called() -> None:
    bus, calls = EventBus(), []
    bus.subscribe("x", lambda **_: calls.append("a"))
    bus.subscribe("x", lambda **_: calls.append("b"))
    bus.emit("x")
    assert calls == ["a", "b"]


def test_unsubscribe() -> None:
    bus, calls = EventBus(), []

    def handler(**_) -> None:
        calls.append(1)

    bus.subscribe("x", handler)
    bus.unsubscribe("x", handler)
    bus.emit("x")
    assert calls == []


def test_emit_without_subscribers_is_safe() -> None:
    EventBus().emit("nobody_listens", value=1)


def test_unsubscribe_during_emit_is_safe() -> None:
    bus, calls = EventBus(), []

    def once(**_) -> None:
        calls.append("once")
        bus.unsubscribe("x", once)

    bus.subscribe("x", once)
    bus.subscribe("x", lambda **_: calls.append("other"))
    bus.emit("x")
    bus.emit("x")
    assert calls == ["once", "other", "other"]