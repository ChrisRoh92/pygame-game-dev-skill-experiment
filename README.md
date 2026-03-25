# Dodge Squares

Small vertical arcade game built with `pygame` for portrait-friendly gameplay and mobile-style video capture.

## Controls

- `Left` / `Right`: move
- `R`: restart after game over
- `ESC`: quit

## Run

1. Install pygame:

```bash
python3 -m pip install pygame
```

2. Start the game:

```bash
python3 main.py
```

## Architecture

- `main.py`: main loop, state handling, spawning, collision, rendering
- `settings.py`: window, colors, sizes, speeds, and other tunables

## What Was Kept Intentionally Simple

- One explicit game loop
- Two clear states: `PLAYING` and `GAME_OVER`
- Rect-based player and enemy logic
- No external assets so the game runs immediately after installing `pygame`
