"""Tests du DwellTimer."""
import pytest

from core.dwell import DwellTimer


def test_fires_after_duration() -> None:
    d = DwellTimer(1.0)
    assert [d.update(0.25, True) for _ in range(4)] == [False, False, False, True]
    assert d.progress == 1.0


def test_fires_only_once_while_hovering() -> None:
    d = DwellTimer(1.0)
    for _ in range(4):
        d.update(0.25, True)
    assert not d.update(0.25, True)
    assert not d.update(0.25, True)


def test_resets_after_grace() -> None:
    d = DwellTimer(1.0, grace=0.1)
    d.update(0.5, True)
    d.update(0.2, False)
    assert d.progress == 0.0


def test_short_glitch_is_tolerated() -> None:
    d = DwellTimer(1.0, grace=0.1)
    d.update(0.5, True)
    d.update(0.05, False)           # perte brève : progression conservée
    assert d.progress == pytest.approx(0.5)
    assert d.update(0.5, True)


def test_can_fire_again_after_leaving() -> None:
    d = DwellTimer(1.0, grace=0.1)
    for _ in range(4):
        d.update(0.25, True)
    d.update(0.2, False)            # sortie > grace : remise à zéro
    assert [d.update(0.25, True) for _ in range(4)] == [False, False, False, True]


def test_invalid_duration_rejected() -> None:
    with pytest.raises(ValueError):
        DwellTimer(0.0)