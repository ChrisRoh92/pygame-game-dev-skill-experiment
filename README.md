# Dodge Squares

Portrait-oriented `pygame` arcade dodge game with a full loop: start menu, escalating runs, power-ups, pause support, game-over screen, and a persistent local high score.

## Requirements

- Python 3
- `pygame`

## Install

```bash
pip install pygame
```

## Run

```bash
python3 main.py
```

## Features

- Start menu with control overview, enemy legend, and power-up legend
- Increasing difficulty through faster enemies and tighter spawn timing
- Three enemy behaviors: bruiser, zigzag, and hunter
- Three power-ups: shield, slow field, and overdrive
- Pause screen and dedicated game-over screen
- Persistent high score saved to `high_score.json`

## Controls

- `ENTER`: start from the menu
- `LEFT` / `RIGHT`: move
- `P`: pause / resume during gameplay
- `R`: restart after game over
- `ENTER`: return to menu after game over
- `ESC`: quit
