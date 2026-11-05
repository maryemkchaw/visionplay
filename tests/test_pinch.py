"""Tests unitaires du pincement (sans caméra)."""
import pytest

from vision.gestures import PinchDetector, thresholds_from_calibration


def test_calibration_thresholds() -> None:
    on, off = thresholds_from_calibration(0.1, 0.9)
    assert on == pytest.approx(0.30)   # 0.1 + 0.25 * 0.8
    assert off == pytest.approx(0.42)  # 0.1 + 0.40 * 0.8


def test_calibration_rejects_invalid_range() -> None:
    with pytest.raises(ValueError):
        thresholds_from_calibration(0.5, 0.5)


def test_invalid_thresholds_rejected() -> None:
    with pytest.raises(ValueError):
        PinchDetector(pinch_on=0.5, pinch_off=0.3)


def test_pinch_started_fires_once() -> None:
    det = PinchDetector(0.30, 0.40)
    first = det.update(0.20)
    assert first.is_pinching and first.started
    second = det.update(0.15)  # toujours serré : pas de nouveau front
    assert second.is_pinching and not second.started


def test_hysteresis_band_keeps_state() -> None:
    det = PinchDetector(0.30, 0.40)
    det.update(0.20)                 # pincement actif
    res = det.update(0.35)           # entre on et off : reste actif
    assert res.is_pinching and not res.released
    res = det.update(0.45)           # au-dessus de off : relâché
    assert not res.is_pinching and res.released


def test_no_pinch_between_thresholds_when_open() -> None:
    det = PinchDetector(0.30, 0.40)
    res = det.update(0.35)           # main ouverte, zone d'hystérésis
    assert not res.is_pinching and not res.started


def test_release_fires_once() -> None:
    det = PinchDetector(0.30, 0.40)
    det.update(0.20)
    assert det.update(0.50).released
    assert not det.update(0.60).released


def test_hand_lost_releases_pinch() -> None:
    det = PinchDetector(0.30, 0.40)
    det.update(0.20)
    res = det.update(None)
    assert res.released and not res.is_pinching
    assert not det.update(None).released  # pas de double relâchement


def test_can_pinch_again_after_release() -> None:
    det = PinchDetector(0.30, 0.40)
    det.update(0.20)
    det.update(0.50)
    assert det.update(0.20).started


def test_set_thresholds_applies_immediately() -> None:
    det = PinchDetector(0.30, 0.40)
    det.set_thresholds(0.10, 0.20)
    assert not det.update(0.25).is_pinching
    assert det.update(0.05).started