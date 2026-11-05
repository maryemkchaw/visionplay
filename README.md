# VisionPlay

Plateforme de mini-jeux interactifs contrôlés par les gestes de la main
(Python, OpenCV, MediaPipe, Pygame).

## Jeux
- Attrape les étoiles (index + pouce, pincement)
- Éclate les bulles (index)
- Trouve la bonne couleur (index, maintien)

## Installation
```bash
python -m venv .venv
# Windows : .venv\\Scripts\\activate   |   Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Tests
```bash
pytest
```

## Architecture
```
Webcam -> HandTracker -> HandState -> Scene -> Rendu Pygame
```
Les jeux ne dépendent que de `HandState`, jamais de MediaPipe ou OpenCV.
