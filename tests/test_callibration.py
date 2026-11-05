"""Tests de CalibrationScene (sans caméra)."""
import pytest

import config
from core.settings import Settings
from scenes.calibration_scene import CalibPhase, CalibrationScene
from tests.fake_hand import make_hand


class _FakeManager:
    def __init__(self) -> None:
        self.changes: list[str] = []

    def change(self, name: str) -> None:
        self.changes.append(name)


@pytest.fixture
def setup(monkeypatch):
    # Ne jamais écrire le vrai profile.json pendant les tests
    monkeypatch.setattr(Settings, "save", lambda self, path=None: None)
    result: list[tuple[float, float]] = []
    manager = _FakeManager()
    scene = CalibrationScene(Settings(), manager, lambda on, off: result.append((on, off)))
    return scene, manager, result


def _feed(scene, seconds: float, distance, step: float = 0.05) -> None:
    for _ in range(int(round(seconds / step))):
        scene.handle_hand(make_hand(pinch_distance=distance))
        scene.update(step)


def _cycle(scene, d_open: float, d_close: float) -> None:
    _feed(scene, 1.0, d_open)
    _feed(scene, 1.0, d_close)


def test_full_calibration(setup) -> None:
    scene, manager, result = setup
    for _ in range(config.CALIB_ROUNDS):
        _cycle(scene, 0.9, 0.1)
    assert scene.phase is CalibPhase.DONE
    on, off = result[0]
    assert on == pytest.approx(0.30)   # 0.1 + 0.25 * 0.8
    assert off == pytest.approx(0.42)  # 0.1 + 0.40 * 0.8
    assert scene.settings.calibrated
    _feed(scene, config.CALIB_DONE_S + 0.2, 0.9)
    assert manager.changes == ["menu"]


def test_moving_hand_is_never_recorded(setup) -> None:
    scene, _, _ = setup
    for i in range(60):  # la distance oscille trop pour être « stable »
        scene.handle_hand(make_hand(pinch_distance=0.6 if i % 2 else 1.0))
        scene.update(0.05)
    assert scene.phase is CalibPhase.OPEN
    assert scene.round_index == 0


def test_hand_loss_resets_hold(setup) -> None:
    scene, _, _ = setup
    _feed(scene, 0.5, 0.9)
    scene.handle_hand(make_hand(detected=False, lost=1.0))
    scene.update(0.05)
    _feed(scene, 0.5, 0.9)  # 0,5 s < 0,7 s : toujours pas enregistré
    assert scene.phase is CalibPhase.OPEN


def test_open_hand_not_accepted_as_pinch(setup) -> None:
    scene, _, _ = setup
    _feed(scene, 1.0, 0.9)           # ouvert enregistré -> phase CLOSE
    assert scene.phase is CalibPhase.CLOSE
    _feed(scene, 3.0, 0.9)           # main toujours ouverte : rejeté
    assert scene.phase is CalibPhase.CLOSE
    assert scene.round_index == 0


def test_small_span_restarts(setup) -> None:
    scene, _, result = setup
    for _ in range(config.CALIB_ROUNDS):
        _cycle(scene, 0.5, 0.29)     # écart 0,21 < CALIB_MIN_SPAN
    assert not result
    assert scene.phase is CalibPhase.OPEN
    assert scene.round_index == 0
    assert scene.message