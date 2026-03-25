# Dodge Squares

Arcade survival game built with `pygame`. Dodge escalating enemy waves, grab power-ups, and chase a locally saved high score.

## Controls

- `Left` / `Right` or `A` / `D`: move
- `Enter`: start from menu or restart after game over
- `P`: pause / resume
- `Esc`: quit

## Features

- Start menu, pause state, and dedicated game over screen
- Three enemy behaviors:
  - straight divers
  - zigzag sweepers
  - tracking hunters
- Two power-ups:
  - `Shield`: blocks one crash while active
  - `Time Warp`: slows enemy movement while active
- Difficulty scaling through tighter spawn intervals and faster enemies
- Persistent high score saved to `highscore.json`

## Run

1. Install pygame:

```bash
python3 -m pip install pygame
```

2. Start the game:

```bash
python3 main.py
```

## Minimal Architecture

- `main.py`: state machine, gameplay loop, enemy and power-up updates, rendering, high score persistence
- `settings.py`: centralized colors, speeds, spawn values, durations, and UI spacing

## What Was Kept Intentionally Simple

- Single main loop with explicit `MENU`, `PLAYING`, `PAUSED`, and `GAME_OVER` states
- Rect-based collision and movement
- No external assets, so the project stays runnable immediately after installing `pygame`
