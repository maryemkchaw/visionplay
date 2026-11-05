"""Tests de BaseGame : compte à rebours, pause main perdue, fin de partie."""
import pytest

import config
from core.scene_manager import SceneManager
from core.settings import Settings
from games.base_game import BaseGame, GameState
from tests.fake_hand import make_hand


class _Dummy(BaseGame):
    duration_s = 5.0

    def handle_playing(self, hand) -> None:
        if hand.pinch_started:
            self.add_score(1)


def _advance(game: BaseGame, seconds: float, hand, step: float = 0.05) -> None:
    for _ in range(int(round(seconds / step))):
        game.handle_hand(hand)
        game.update(step)


@pytest.fixture
def game() -> _Dummy:
    return _Dummy(Settings(), SceneManager())


def _start_playing(game: _Dummy) -> None:
    _advance(game, config.COUNTDOWN_START * config.COUNTDOWN_STEP_S + 0.2, make_hand())
    assert game.state is GameState.PLAYING


def test_countdown_then_playing(game: _Dummy) -> None:
    assert game.state is GameState.COUNTDOWN
    _start_playing(game)


def test_pinch_ignored_during_countdown(game: _Dummy) -> None:
    _advance(game, 1.0, make_hand(pinch_started=True))
    assert game.state is GameState.COUNTDOWN
    assert game.score == 0


def test_short_hand_loss_does_not_pause(game: _Dummy) -> None:
    _start_playing(game)
    _advance(game, 0.2, make_hand(detected=False, lost=config.HAND_LOST_PAUSE_S - 0.2))
    assert game.state is GameState.PLAYING


def test_hand_lost_pauses_and_freezes_timer(game: _Dummy) -> None:
    _start_playing(game)
    before = game.time_left
    _advance(game, 1.0, make_hand(detected=False, lost=config.HAND_LOST_PAUSE_S + 0.1))
    assert game.state is GameState.PAUSED
    assert game.time_left == before  # chrono gelé


def test_resume_after_hand_returns(game: _Dummy) -> None:
    _start_playing(game)
    _advance(game, 0.2, make_hand(detected=False, lost=config.HAND_LOST_PAUSE_S + 0.1))
    assert game.state is GameState.PAUSED
    _advance(game, config.RESUME_GRACE_S + 0.2, make_hand())
    assert game.state is GameState.PLAYING


def test_game_finishes_when_time_is_up(game: _Dummy) -> None:
    _start_playing(game)
    _advance(game, game.duration_s + 0.5, make_hand())
    assert game.state is GameState.FINISHED
    assert game.time_left == 0.0