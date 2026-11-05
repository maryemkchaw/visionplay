"""Camera : capture OpenCV avec effet miroir."""
from __future__ import annotations

import os
from typing import Optional

import cv2
import numpy as np


class Camera:
    def __init__(self, index: int = 0, width: int = 640, height: int = 480) -> None:
        # CAP_DSHOW accélère l'ouverture de la webcam sous Windows
        backend = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
        self._cap = cv2.VideoCapture(index, backend)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        if not self._cap.isOpened():
            raise RuntimeError(f"Impossible d'ouvrir la webcam (index {index}).")

    def read(self) -> Optional[np.ndarray]:
        """Retourne une frame BGR en miroir, ou None si la lecture échoue."""
        ok, frame = self._cap.read()
        if not ok:
            return None
        return cv2.flip(frame, 1)  # miroir : bouger à droite = curseur à droite

    def release(self) -> None:
        self._cap.release()