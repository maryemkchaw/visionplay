"""Fabrique de faux HandState pour tester sans caméra."""
from vision.hand_state import HandState


def make_hand(index=(100, 100), thumb=(120, 120), pinching=False, started=False) -> HandState:
    return HandState(
        detected=True,
        index_tip=index,
        thumb_tip=thumb,
        is_pinching=pinching,
        pinch_started=started,
    )
