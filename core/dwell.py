"""DwellTimer : sélection par maintien (menu, bouton Retour, cartes de couleur)."""
from __future__ import annotations

import config


class DwellTimer:
    """update(dt, active) renvoie True une seule fois quand la durée est atteinte.

    - active=True  : la progression avance.
    - active=False : la progression est gelée pendant `grace` secondes
      (tremblement, perte de détection brève), puis remise à zéro.
    - Après déclenchement, rien ne se redéclenche tant que le curseur n'a pas
      quitté la cible plus longtemps que `grace`.
    """

    def __init__(self, duration: float, grace: float = config.DWELL_GRACE_S) -> None:
        self._grace = grace
        self._duration = 1.0
        self.set_duration(duration)
        self._elapsed = 0.0
        self._idle = 0.0
        self._fired = False

    @property
    def progress(self) -> float:
        """0.0 à 1.0, pour dessiner le cercle de progression."""
        return min(1.0, self._elapsed / self._duration)

    def set_duration(self, duration: float) -> None:
        if duration <= 0.0:
            raise ValueError("duration must be positive.")
        self._duration = duration

    def update(self, dt: float, active: bool) -> bool:
        if active:
            self._idle = 0.0
            if self._fired:
                return False
            self._elapsed += dt
            if self._elapsed >= self._duration:
                self._elapsed = self._duration
                self._fired = True
                return True
            return False

        self._idle += dt
        if self._idle >= self._grace:
            self.reset()
        return False

    def reset(self) -> None:
        self._elapsed = 0.0
        self._idle = 0.0
        self._fired = False