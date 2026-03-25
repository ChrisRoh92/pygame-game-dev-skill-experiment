---
name: game-design
description: Game design guidance for shaping or refining games. Use when Codex needs to define a core loop, draft or tighten a lightweight GDD, balance difficulty, choose reward schedules, plan progression, analyze player motivation, or turn a rough game idea into a playable prototype plan.
---

# Game Design

## Overview

Turn vague ideas into clear game design outputs that can be prototyped and tested quickly.
Optimize for fun in the first playable loop, then for clarity, pacing, and iteration.

## Design Workflow

Follow this order unless the user asks for a narrower task:

1. Define the fantasy in one sentence.
2. Identify the player's primary verbs.
3. Reduce the experience to a 30-second core loop.
4. Choose the target motivation profile.
5. Map progression, rewards, and challenge ramp.
6. Call out assumptions that require playtesting.

When responding, prefer concrete outputs over abstract theory.

## Build the Core Loop

Express the loop in this shape:

`ACTION -> FEEDBACK -> REWARD -> REPEAT`

Apply these checks:

- Name the player action in plain language.
- Describe immediate feedback from the game.
- State the reward the player receives or feels.
- Ensure the reward points back to the next action.
- Keep the first loop understandable in about 30 seconds of play.

Use genre-appropriate examples when helpful:

- Platformer: `Run -> Jump -> Land -> Collect`
- Shooter: `Aim -> Shoot -> Defeat -> Loot`
- Puzzle: `Observe -> Think -> Solve -> Advance`
- RPG: `Explore -> Fight -> Level -> Gear`

## Draft a Lightweight GDD

Use a compact GDD by default. Include only what helps the next prototype or decision.

Cover these sections:

- Pitch: one-sentence concept.
- Core loop: the repeatable short loop.
- Mechanics: systems, verbs, fail states, and constraints.
- Progression: how the player grows or unlocks content.
- Art style: visual direction and mood.
- Audio: sound direction, feedback, and atmosphere.

Keep the GDD living. Update it after playtests instead of polishing it into a museum piece.

## Choose Player Motivations

Use motivation types to decide what the design should emphasize:

- Achiever: optimize for goals, mastery, completion, and measurable progress.
- Explorer: optimize for discovery, secrets, experimentation, and world depth.
- Socializer: optimize for interaction, cooperation, expression, and shared moments.
- Killer: optimize for competition, dominance, pressure, and outplay.

Do not optimize equally for every type unless the project truly supports it. State the primary target and secondary targets explicitly.

## Shape Rewards

Choose reward schedules deliberately:

- Fixed: use for predictable milestones, onboarding, and trust-building.
- Variable: use for surprise, replayability, and loot tension.
- Ratio: use when effort should map clearly to payoff.

Avoid using variable rewards as a substitute for weak core gameplay.

## Balance Difficulty

Design around flow:

- Too hard -> frustration -> quit.
- Too easy -> boredom -> quit.
- Just right -> flow -> engagement.

Balance with one or more of these approaches:

- Dynamic: adapt to player skill or recent performance.
- Selection: let the player choose challenge level or modifiers.
- Accessibility: provide settings that widen access without trivializing intent.

When reviewing balance, name the tuning levers explicitly. Typical levers include enemy health, damage, speed, resource scarcity, checkpoint spacing, and information clarity.

## Plan Progression

Mix progression types intentionally:

- Skill progression: the player becomes better.
- Power progression: the character becomes stronger.
- Content progression: areas, tools, or modes unlock.
- Story progression: the narrative advances.

Apply these pacing rules:

- Deliver early wins to hook the player.
- Increase challenge gradually.
- Insert rest beats between intense sequences.
- Offer meaningful choices, not just bigger numbers.

## Avoid Common Design Mistakes

Avoid these anti-patterns:

- Design in isolation. Playtest early and often.
- Polish before finding the fun.
- Force one valid playstyle when expression would improve the game.
- Punish failure so hard that experimentation stops.

Prefer iteration over certainty. Fun is usually discovered through repeated testing, not through immaculate prose alone.

## Output Patterns

When the user asks for design help, favor one of these output shapes:

- Concept pass: pitch, target player, core loop, pillars, prototype scope.
- GDD pass: compact sections for pitch, loop, mechanics, progression, art, and audio.
- Balance pass: current problem, likely cause, tuning levers, experiment plan.
- Progression pass: early game, mid game, late game, unlock rhythm, reward cadence.
- Review pass: strengths, risks, anti-patterns, and next playtest questions.
