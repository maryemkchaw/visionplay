"""HandTracker : MediaPipe Hands -> HandState."""
from __future__ import annotations

import cv2
import mediapipe as mp
import numpy as np

from vision.hand_state import HandState

# Indices des landmarks MediaPipe
WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_MCP = 9  # base du majeur


class HandTracker:
    def __init__(
        self,
        max_hands: int = 1,
        detection_conf: float = 0.6,
        tracking_conf: float = 0.5,
        model_complexity: int = 0,  # 0 = rapide, 1 = plus précis
    ) -> None:
        self._hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            model_complexity=model_complexity,
            min_detection_confidence=detection_conf,
            min_tracking_confidence=tracking_conf,
        )

    def update(self, frame_bgr: np.ndarray, out_w: int, out_h: int) -> HandState:
        """Analyse une frame et retourne un HandState.

        out_w / out_h : taille de la surface cible (pixels) dans laquelle
        on exprime les coordonnées (fenêtre de test ou écran Pygame).
        """
        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)  # MediaPipe attend du RGB
        rgb.flags.writeable = False
        result = self._hands.process(rgb)

        if not result.multi_hand_landmarks:
            return HandState.empty()

        landmarks = result.multi_hand_landmarks[0].landmark
        handedness = result.multi_handedness[0].classification[0].label

        norm = np.array([[p.x, p.y] for p in landmarks])  # coordonnées 0..1

        # Distance de pincement normalisée, calculée en pixels caméra
        # (évite la déformation due au format 4:3 de l'image)
        px = norm * np.array([w, h])
        hand_size = float(np.linalg.norm(px[WRIST] - px[MIDDLE_MCP]))
        pinch = None
        if hand_size > 1e-6:
            pinch = float(np.linalg.norm(px[THUMB_TIP] - px[INDEX_TIP]) / hand_size)

        index_tip = (int(norm[INDEX_TIP][0] * out_w), int(norm[INDEX_TIP][1] * out_h))
        thumb_tip = (int(norm[THUMB_TIP][0] * out_w), int(norm[THUMB_TIP][1] * out_h))

        return HandState(
            detected=True,
            index_tip=index_tip,
            thumb_tip=thumb_tip,
            pinch_distance=pinch,
            handedness=handedness,
        )

    def close(self) -> None:
        self._hands.close()