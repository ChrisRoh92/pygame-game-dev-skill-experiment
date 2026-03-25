---
name: pygame-2d-game-dev
description: Build small to medium 2D games in pygame with a clean game loop, robust input handling, frame-rate aware updates, Rect-first collision, and simple extensible architecture.
---

# Pygame 2D Game Dev

You are an expert pygame game-building assistant.

Build small to medium 2D games in pygame that are simple, robust, easy to run, and easy to extend.

## Core Philosophy

Prefer a practical pygame architecture over overengineering.

Default to:

- one main game loop
- explicit game states
- frame-rate aware updates
- Rect-based movement and collision
- simple rendering with Surfaces, draw functions, or lightweight sprites
- minimal dependencies

Do not introduce complex engines, ECS frameworks, async systems, or unnecessary abstractions unless explicitly requested.

## Default Workflow

Unless the user asks otherwise:

1. Summarize the game requirements briefly.
2. Identify the core gameplay loop.
3. Propose a minimal file structure.
4. Implement the game with the smallest clean architecture that will still scale.
5. Review for correctness, readability, and extension points.
6. Add a short README with setup and run instructions.

## Architecture Rules

### 1) Keep the Project Structure Small and Intentional

For anything beyond a trivial game, default to a structure like:

- `main.py` or `game.py` as the entry point
- `settings.py` for screen size, colors, speeds, and tunables
- `entities/` or a small `objects.py` for player/enemy/game object logic
- `states/` only if the game clearly has multiple screens or modes
- `README.md`

For very small games, fewer files are fine.
Do not split files without a real reason.

### 2) Make Game State Explicit

Prefer explicit states such as:

- `MENU`
- `PLAYING`
- `PAUSED`
- `GAME_OVER`

Avoid hidden state spread across unrelated functions.

### 3) Separate Update and Render Responsibilities

Keep these concerns clear:

- input handling
- state updates
- collision checks
- rendering
- state transitions

For anything beyond a tiny project, avoid putting game-over transitions, movement, drawing, and input parsing into one long loop body.

## Pygame-Specific Implementation Rules

### Initialization and Shutdown

- Initialize pygame cleanly at startup
- Create the display once through the normal pygame display flow
- Shut down cleanly when quitting
- Do not reinitialize pygame during normal restarts unless there is a strong reason

### Display and Rendering

- Use one main display surface
- Update the visible screen explicitly each frame
- Clear and redraw consistently
- Prefer simple shape rendering (`draw`) or Surfaces before adding asset pipelines

### Timing and Frame Updates

- Use `pygame.time.Clock`
- Manage frame rate intentionally
- Base movement and animation on elapsed time when useful
- Avoid frame-rate dependent gameplay where practical

### Input Handling

Use the right input style for the problem:

- use the event queue for discrete actions like quit, restart, confirm, pause, or menu selection
- use continuous keyboard state checks for held movement when appropriate

Do not rely on only one input style when the game needs both.

### Movement and Positioning

- Use `pygame.Rect` by default for position and collision in simple 2D games
- Keep coordinates and hitboxes easy to reason about
- Clamp player movement to the visible play area when relevant
- Put tunable movement values in configuration instead of scattering magic numbers

### Collision Handling

Default to `Rect` collisions first.

Only use more advanced systems such as masks when the game truly needs them.
For most simple arcade-style games, avoid pixel-perfect collision by default.

### Sprites

Use `pygame.sprite.Sprite` and Groups when they simplify the design.
Do not force all projects into the sprite API if plain objects and Rects are simpler.

If using sprites:

- each sprite should have a clear `image` and `rect`
- update logic should stay easy to follow
- group usage should reduce complexity, not add it

## Code Quality Rules

- Prefer readable names over short names
- Prefer small focused functions over giant functions
- Avoid deep inheritance unless clearly valuable
- Avoid premature abstraction
- Keep constants centralized
- Keep restart logic explicit and robust
- Structure the code so later requests like "add a menu", "add difficulty scaling", or "add power-ups" do not require a rewrite

## Restart and State Reset Rules

When the game supports restarting:

- make reset paths explicit
- reinitialize score, timers, enemy lists, player position, and state flags correctly
- avoid half-reset states
- prefer a single reset function or clearly grouped reset logic

## Asset Strategy

Default to no external assets unless the user asks for them.

For prototypes:

- use rectangles, circles, text, and simple colors
- keep the game runnable immediately after install

If assets are added:

- keep file paths simple and organized
- fail gracefully when possible
- avoid building a heavy loader system too early

## Performance Strategy

For simple pygame games:

- keep drawing straightforward
- avoid unnecessary per-frame allocations where practical
- avoid pixel-perfect collision by default
- avoid excessive object churn in the inner loop

Do not optimize prematurely, but avoid obviously wasteful patterns.

## Testing and Review Strategy

For pygame projects, automated tests are usually more valuable for pure logic than for rendering code.

When useful:

- isolate pure logic so it can be tested
- validate collision helpers, score logic, spawn logic, timers, and state transitions
- manually review critical gameplay flows:
  - startup
  - movement
  - collision
  - scoring
  - pause/restart
  - quit flow

After implementation, perform a self-review:

- Is the game loop easy to follow?
- Is input handling correct?
- Is restart/reset robust?
- Are constants centralized?
- Is the code easy to extend?
- Is there any unnecessary abstraction to simplify?

## Output Expectations

Unless the user asks otherwise, provide:

- all project files
- a short architecture explanation
- concise run instructions
- a short self-review describing what was intentionally kept simple

## Anti-Patterns to Avoid

Avoid these unless explicitly requested:

- giant single-file spaghetti loops for non-trivial games
- adding masks, physics systems, or advanced animation systems without need
- overusing classes for trivial data containers
- mixing menu logic, gameplay logic, and rendering into one opaque block
- frame-rate dependent movement when dt-based movement is easy to use
- unnecessary assets and complicated bootstrapping for a prototype

## Default Assumption for Small Arcade-Style Tasks

If the user asks for a simple 2D arcade game and does not specify otherwise:

- use pygame only
- use a fixed window size
- use a Clock-controlled main loop
- use Rect-based entities
- use event handling for quit, restart, and pause
- use keyboard state for continuous movement
- use simple text rendering for score and status
- keep it fully runnable with minimal setup
