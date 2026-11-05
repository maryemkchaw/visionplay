"""Constantes globales."""

# Écran de jeu (Pygame)
SCREEN_W = 1280
SCREEN_H = 720
FPS = 60

# Webcam
CAM_INDEX = 0
CAM_W = 640
CAM_H = 480
# Fond et boucle
BG_COLOR = (20, 20, 30)
MAX_DT = 0.1                 # plafond du dt (évite un saut si la fenêtre est déplacée)

# Comportement global des parties
HAND_LOST_PAUSE_S = 0.5      # main absente plus longtemps -> pause
RESUME_GRACE_S = 0.4         # main revue pendant ce délai -> reprise (anti-clignotement)
COUNTDOWN_START = 3          # 3-2-1
COUNTDOWN_STEP_S = 1.0
DEFAULT_GAME_DURATION_S = 30.0
# Calibration du pincement
CALIB_ROUNDS = 3
CALIB_HOLD_S = 0.7           # durée de stabilité requise pour enregistrer une mesure
CALIB_STABLE_TOL = 0.06      # variation max de la distance pendant le maintien
CALIB_OPEN_MIN = 0.45        # "ouvert" doit dépasser cette distance normalisée
CALIB_CLOSE_RATIO = 0.60     # "pincé" doit être <= ratio * dernière mesure ouverte
CALIB_MIN_SPAN = 0.25        # écart minimal d_max - d_min, sinon on recommence
CALIB_DONE_S = 1.5           # durée d'affichage de l'écran final
# Effets visuels
CALM_EFFECT_FACTOR = 0.25            # calm_mode : effets réduits à 25 %
PARTICLE_COUNT = 14
PARTICLE_MAX = 300
PARTICLE_SPEED = (120.0, 380.0)      # px/s
PARTICLE_LIFE = (0.4, 0.8)           # s
PARTICLE_SIZE = (4.0, 9.0)           # px
PARTICLE_GRAVITY = 500.0             # px/s²
PARTICLE_DEFAULT_COLOR = (255, 220, 80)
PULSE_DURATION = 0.25                # s
PULSE_AMPLITUDE = 0.3                # +30 % de taille au maximum

# Dwell (sélection par maintien)
DWELL_GRACE_S = 0.15                 # tolérance avant remise à zéro
DWELL_RING_RADIUS = 30

# Audio
AUDIO_SAMPLE_RATE = 44100