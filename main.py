import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

import pygame


WIDTH = 540
HEIGHT = 960
FPS = 60
MARGIN = 24

BACKGROUND = (14, 17, 26)
BACKGROUND_GLOW = (26, 34, 54)
GRID = (32, 39, 58)
PLAYER_COLOR = (255, 212, 90)
PLAYER_HIGHLIGHT = (255, 241, 192)
TEXT_COLOR = (244, 247, 255)
MUTED_TEXT = (151, 163, 187)
ACCENT = (83, 184, 255)
GOOD = (114, 255, 186)
WARNING = (255, 151, 83)
PANEL = (18, 23, 36)
PANEL_BORDER = (74, 90, 128)
OVERLAY = (6, 8, 14, 212)

PLAYER_WIDTH = 110
PLAYER_HEIGHT = 36
PLAYER_SPEED = 430
PLAYER_Y = HEIGHT - 118

ENEMY_MIN_SIZE = 54
ENEMY_MAX_SIZE = 118
ENEMY_BASE_SPEED = 265
SPAWN_INTERVAL = 0.88

POWERUP_SIZE = 46
HIGH_SCORE_FILE = Path(__file__).with_name("high_score.json")

STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_GAME_OVER = "game_over"

POWERUP_INFO = {
    "shield": {
        "label": "Shield",
        "badge": "SHIELD",
        "marker": "S",
        "color": (117, 219, 255),
        "duration": 10.0,
    },
    "slow": {
        "label": "Slow Field",
        "badge": "SLOW",
        "marker": "T",
        "color": (124, 174, 255),
        "duration": 7.0,
    },
    "overdrive": {
        "label": "Overdrive",
        "badge": "2X SCORE",
        "marker": "2X",
        "color": (255, 176, 72),
        "duration": 8.0,
    },
}

ENEMY_INFO = {
    "straight": {
        "label": "Bruiser",
        "fill": (255, 94, 94),
        "outline": (255, 200, 200),
        "marker": "B",
    },
    "zigzag": {
        "label": "Zigzag",
        "fill": (255, 104, 171),
        "outline": (255, 211, 232),
        "marker": "Z",
    },
    "hunter": {
        "label": "Hunter",
        "fill": (255, 152, 82),
        "outline": (255, 224, 198),
        "marker": "H",
    },
}


@dataclass
class Enemy:
    rect: pygame.Rect
    behavior: str
    speed_y: float
    x: float
    y: float
    speed_x: float = 0.0
    phase: float = 0.0


@dataclass
class PowerUp:
    rect: pygame.Rect
    kind: str
    speed_y: float
    x: float
    y: float


@dataclass
class GameSession:
    player: pygame.Rect
    player_x: float
    enemies: list[Enemy] = field(default_factory=list)
    powerups: list[PowerUp] = field(default_factory=list)
    effects: dict[str, float] = field(default_factory=dict)
    elapsed_time: float = 0.0
    spawn_timer: float = 0.0
    powerup_timer: float = 0.0
    next_powerup_spawn: float = 8.0
    score: float = 0.0


def load_high_score() -> int:
    try:
        data = json.loads(HIGH_SCORE_FILE.read_text())
        return max(0, int(data.get("high_score", 0)))
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        return 0


def save_high_score(high_score: int) -> None:
    try:
        HIGH_SCORE_FILE.write_text(json.dumps({"high_score": int(high_score)}))
    except OSError:
        pass


def create_session() -> GameSession:
    player = pygame.Rect(
        (WIDTH - PLAYER_WIDTH) // 2,
        PLAYER_Y,
        PLAYER_WIDTH,
        PLAYER_HEIGHT,
    )
    return GameSession(
        player=player,
        player_x=float(player.x),
        next_powerup_spawn=random.uniform(8.0, 13.0),
    )


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def effect_active(session: GameSession, name: str) -> bool:
    return session.effects.get(name, 0.0) > 0.0


def apply_powerup(session: GameSession, kind: str) -> None:
    session.effects[kind] = POWERUP_INFO[kind]["duration"]
    session.score += 60


def update_effects(session: GameSession, dt: float) -> None:
    expired = []
    for name, remaining in session.effects.items():
        remaining = max(0.0, remaining - dt)
        session.effects[name] = remaining
        if remaining <= 0.0:
            expired.append(name)

    for name in expired:
        del session.effects[name]


def spawn_enemy(elapsed_time: float) -> Enemy:
    difficulty = 1.0 + elapsed_time / 20.0
    behavior = random.choices(
        ["straight", "zigzag", "hunter"],
        weights=(
            max(2.4, 4.5 - elapsed_time * 0.03),
            2.6 + elapsed_time * 0.03,
            1.7 + elapsed_time * 0.025,
        ),
        k=1,
    )[0]

    size = random.randint(ENEMY_MIN_SIZE, ENEMY_MAX_SIZE)
    x = random.randint(MARGIN, WIDTH - size - MARGIN)
    y = -size - random.randint(0, 160)
    speed_y = ENEMY_BASE_SPEED + difficulty * 24 + random.randint(0, 110)
    speed_x = 0.0
    phase = random.uniform(0.0, math.tau)

    if behavior == "zigzag":
        size = random.randint(52, 92)
        x = random.randint(MARGIN, WIDTH - size - MARGIN)
        speed_y += 20
        speed_x = random.choice([-1.0, 1.0]) * (135 + difficulty * 28)
    elif behavior == "hunter":
        size = random.randint(52, 84)
        x = random.randint(MARGIN, WIDTH - size - MARGIN)
        speed_y += 10
        speed_x = 95 + difficulty * 20
    else:
        size = random.randint(76, 120)
        x = random.randint(MARGIN, WIDTH - size - MARGIN)
        speed_y += 35

    rect = pygame.Rect(x, y, size, size)
    return Enemy(
        rect=rect,
        behavior=behavior,
        speed_y=speed_y,
        x=float(x),
        y=float(y),
        speed_x=speed_x,
        phase=phase,
    )


def spawn_powerup() -> PowerUp:
    kind = random.choice(list(POWERUP_INFO))
    x = random.randint(MARGIN, WIDTH - POWERUP_SIZE - MARGIN)
    y = -POWERUP_SIZE - random.randint(0, 120)
    rect = pygame.Rect(x, y, POWERUP_SIZE, POWERUP_SIZE)
    return PowerUp(
        rect=rect,
        kind=kind,
        speed_y=random.uniform(165.0, 220.0),
        x=float(x),
        y=float(y),
    )


def update_enemy(enemy: Enemy, session: GameSession, dt: float) -> None:
    enemy.y += enemy.speed_y * dt

    if enemy.behavior == "zigzag":
        enemy.x += enemy.speed_x * dt
        left_bound = MARGIN
        right_bound = WIDTH - enemy.rect.width - MARGIN
        if enemy.x <= left_bound or enemy.x >= right_bound:
            enemy.x = clamp(enemy.x, left_bound, right_bound)
            enemy.speed_x *= -1
    elif enemy.behavior == "hunter":
        target = session.player.centerx - enemy.rect.width / 2
        direction = 0.0
        if target > enemy.x + 4:
            direction = 1.0
        elif target < enemy.x - 4:
            direction = -1.0
        enemy.x += direction * enemy.speed_x * dt
        enemy.x = clamp(enemy.x, MARGIN, WIDTH - enemy.rect.width - MARGIN)
    else:
        enemy.x += math.sin(session.elapsed_time * 1.8 + enemy.phase) * 18 * dt
        enemy.x = clamp(enemy.x, MARGIN, WIDTH - enemy.rect.width - MARGIN)

    enemy.rect.topleft = (int(enemy.x), int(enemy.y))


def update_powerup(powerup: PowerUp, dt: float) -> None:
    powerup.y += powerup.speed_y * dt
    powerup.rect.topleft = (int(powerup.x), int(powerup.y))


def draw_background(screen: pygame.Surface, scene_time: float, session: GameSession | None) -> None:
    screen.fill(BACKGROUND)

    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    pygame.draw.circle(glow, (*BACKGROUND_GLOW, 105), (WIDTH // 2, 210), 260)
    pygame.draw.circle(glow, (*ACCENT, 36), (WIDTH // 2, HEIGHT - 120), 180)

    if session and effect_active(session, "slow"):
        pygame.draw.circle(glow, (124, 174, 255, 72), (WIDTH // 2, HEIGHT // 2), 360)
    if session and effect_active(session, "overdrive"):
        pygame.draw.circle(glow, (255, 176, 72, 52), (WIDTH // 2, HEIGHT - 90), 200)

    screen.blit(glow, (0, 0))

    scroll = int(scene_time * 220) % 80
    for y in range(-80, HEIGHT + 80, 80):
        pygame.draw.line(screen, GRID, (0, y + scroll), (WIDTH, y + scroll), 2)

    for x in range(0, WIDTH, 90):
        pygame.draw.line(screen, GRID, (x, 0), (x, HEIGHT), 2)

    pygame.draw.rect(screen, (8, 10, 18), (0, 0, WIDTH, 10))
    pygame.draw.rect(screen, (8, 10, 18), (0, HEIGHT - 10, WIDTH, 10))


def draw_panel(screen: pygame.Surface, rect: pygame.Rect, fill: tuple[int, ...], border: tuple[int, ...]) -> None:
    pygame.draw.rect(screen, fill, rect, border_radius=24)
    pygame.draw.rect(screen, border, rect, width=2, border_radius=24)


def draw_player(screen: pygame.Surface, rect: pygame.Rect, session: GameSession) -> None:
    shadow_rect = rect.move(0, 10)
    pygame.draw.rect(screen, (0, 0, 0), shadow_rect, border_radius=14)

    if effect_active(session, "shield"):
        shield_rect = rect.inflate(30, 28)
        pygame.draw.ellipse(screen, (117, 219, 255), shield_rect, width=3)

    if effect_active(session, "overdrive"):
        trail = rect.inflate(22, 10).move(0, 18)
        pygame.draw.ellipse(screen, (255, 176, 72), trail)

    pygame.draw.rect(screen, PLAYER_COLOR, rect, border_radius=14)
    pygame.draw.rect(screen, PLAYER_HIGHLIGHT, rect, width=4, border_radius=14)


def draw_enemy(screen: pygame.Surface, enemy: Enemy, marker_font: pygame.font.Font) -> None:
    info = ENEMY_INFO[enemy.behavior]
    shadow_rect = enemy.rect.move(0, 8)
    pygame.draw.rect(screen, (0, 0, 0), shadow_rect, border_radius=12)
    pygame.draw.rect(screen, info["fill"], enemy.rect, border_radius=12)
    pygame.draw.rect(screen, info["outline"], enemy.rect, width=4, border_radius=12)

    marker = marker_font.render(info["marker"], True, info["outline"])
    screen.blit(marker, marker.get_rect(center=enemy.rect.center))


def draw_powerup(screen: pygame.Surface, powerup: PowerUp, marker_font: pygame.font.Font) -> None:
    info = POWERUP_INFO[powerup.kind]
    shadow_rect = powerup.rect.move(0, 6)
    pygame.draw.ellipse(screen, (0, 0, 0), shadow_rect)
    pygame.draw.ellipse(screen, info["color"], powerup.rect)
    pygame.draw.ellipse(screen, (250, 252, 255), powerup.rect, width=3)

    marker = marker_font.render(info["marker"], True, BACKGROUND)
    screen.blit(marker, marker.get_rect(center=powerup.rect.center))


def draw_hud(
    screen: pygame.Surface,
    session: GameSession,
    high_score: int,
    hud_font: pygame.font.Font,
    small_font: pygame.font.Font,
) -> None:
    current_score = int(session.score)
    live_high_score = max(high_score, current_score)

    score_label = small_font.render("SCORE", True, MUTED_TEXT)
    score_value = hud_font.render(f"{current_score:05d}", True, TEXT_COLOR)
    high_label = small_font.render("HIGH SCORE", True, MUTED_TEXT)
    high_value = small_font.render(f"{live_high_score:05d}", True, ACCENT)
    wave_label = small_font.render(f"WAVE {1 + int(session.elapsed_time // 15)}", True, WARNING)
    hint = small_font.render("LEFT/RIGHT move   P pause   ESC quit", True, MUTED_TEXT)

    screen.blit(score_label, (MARGIN, 20))
    screen.blit(score_value, (MARGIN - 2, 46))
    screen.blit(high_label, (MARGIN, 132))
    screen.blit(high_value, (MARGIN, 160))
    screen.blit(wave_label, (MARGIN, 196))
    screen.blit(hint, hint.get_rect(midbottom=(WIDTH // 2, HEIGHT - 26)))

    active_effects = [(name, remaining) for name, remaining in session.effects.items() if remaining > 0.0]
    panel_x = WIDTH - 170
    label = small_font.render("ACTIVE", True, MUTED_TEXT)
    screen.blit(label, (panel_x, 22))

    if not active_effects:
        inactive = small_font.render("No power-up", True, MUTED_TEXT)
        screen.blit(inactive, (panel_x, 54))
        return

    for index, (name, remaining) in enumerate(sorted(active_effects)):
        info = POWERUP_INFO[name]
        badge_rect = pygame.Rect(panel_x - 8, 52 + index * 58, 154, 44)
        pygame.draw.rect(screen, PANEL, badge_rect, border_radius=16)
        pygame.draw.rect(screen, info["color"], badge_rect, width=2, border_radius=16)

        text = small_font.render(info["badge"], True, TEXT_COLOR)
        timer = small_font.render(f"{remaining:0.1f}s", True, info["color"])
        screen.blit(text, (badge_rect.x + 12, badge_rect.y + 6))
        screen.blit(timer, (badge_rect.x + 12, badge_rect.y + 22))


def draw_menu(
    screen: pygame.Surface,
    high_score: int,
    title_font: pygame.font.Font,
    hud_font: pygame.font.Font,
    body_font: pygame.font.Font,
    marker_font: pygame.font.Font,
    scene_time: float,
) -> None:
    title = title_font.render("DODGE SQUARES", True, TEXT_COLOR)
    subtitle = body_font.render("Arcade survival. Less prototype, more trouble.", True, MUTED_TEXT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, 112)))
    screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 164)))

    high_label = body_font.render("HIGH SCORE", True, MUTED_TEXT)
    high_value = hud_font.render(f"{high_score:05d}", True, ACCENT)
    screen.blit(high_label, high_label.get_rect(center=(WIDTH // 2, 242)))
    screen.blit(high_value, high_value.get_rect(center=(WIDTH // 2, 298)))

    controls_rect = pygame.Rect(42, 360, WIDTH - 84, 214)
    draw_panel(screen, controls_rect, PANEL, PANEL_BORDER)
    controls_title = body_font.render("Controls", True, TEXT_COLOR)
    controls = [
        "ENTER   start a run",
        "LEFT / RIGHT   dodge",
        "P   pause during gameplay",
        "ESC   quit",
    ]
    screen.blit(controls_title, (controls_rect.x + 22, controls_rect.y + 20))
    for index, line in enumerate(controls):
        line_surface = body_font.render(line, True, MUTED_TEXT)
        screen.blit(line_surface, (controls_rect.x + 22, controls_rect.y + 66 + index * 34))

    legends_top = 608
    enemy_rect = pygame.Rect(42, legends_top, WIDTH // 2 - 52, 228)
    power_rect = pygame.Rect(WIDTH // 2 + 10, legends_top, WIDTH // 2 - 52, 228)
    draw_panel(screen, enemy_rect, PANEL, PANEL_BORDER)
    draw_panel(screen, power_rect, PANEL, PANEL_BORDER)

    enemy_title = body_font.render("Enemy Types", True, TEXT_COLOR)
    power_title = body_font.render("Power-Ups", True, TEXT_COLOR)
    screen.blit(enemy_title, (enemy_rect.x + 18, enemy_rect.y + 18))
    screen.blit(power_title, (power_rect.x + 18, power_rect.y + 18))

    for index, behavior in enumerate(("straight", "zigzag", "hunter")):
        info = ENEMY_INFO[behavior]
        sample = pygame.Rect(enemy_rect.x + 18, enemy_rect.y + 58 + index * 54, 40, 40)
        sample_enemy = Enemy(sample, behavior, 0.0, float(sample.x), float(sample.y))
        draw_enemy(screen, sample_enemy, marker_font)
        text = body_font.render(info["label"], True, MUTED_TEXT)
        screen.blit(text, (sample.x + 58, sample.y + 8))

    for index, kind in enumerate(("shield", "slow", "overdrive")):
        info = POWERUP_INFO[kind]
        sample = pygame.Rect(power_rect.x + 18, power_rect.y + 58 + index * 54, 40, 40)
        sample_power = PowerUp(sample, kind, 0.0, float(sample.x), float(sample.y))
        draw_powerup(screen, sample_power, marker_font)
        text = body_font.render(info["label"], True, MUTED_TEXT)
        screen.blit(text, (sample.x + 58, sample.y + 8))

    blink = 0.55 + 0.45 * math.sin(scene_time * 5.0)
    prompt_color = tuple(int(MUTED_TEXT[i] * (1.0 - blink) + TEXT_COLOR[i] * blink) for i in range(3))
    prompt = body_font.render("Press ENTER to start", True, prompt_color)
    screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, HEIGHT - 56)))


def draw_pause_overlay(
    screen: pygame.Surface,
    title_font: pygame.font.Font,
    body_font: pygame.font.Font,
) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(OVERLAY)
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(74, 328, WIDTH - 148, 222)
    draw_panel(screen, panel, PANEL, PANEL_BORDER)
    title = title_font.render("PAUSED", True, TEXT_COLOR)
    line_one = body_font.render("Press P to continue the run.", True, MUTED_TEXT)
    line_two = body_font.render("Press ESC if the squares have won.", True, MUTED_TEXT)
    screen.blit(title, title.get_rect(center=(WIDTH // 2, panel.y + 72)))
    screen.blit(line_one, line_one.get_rect(center=(WIDTH // 2, panel.y + 132)))
    screen.blit(line_two, line_two.get_rect(center=(WIDTH // 2, panel.y + 170)))


def draw_game_over(
    screen: pygame.Surface,
    final_score: int,
    high_score: int,
    new_high_score: bool,
    title_font: pygame.font.Font,
    hud_font: pygame.font.Font,
    body_font: pygame.font.Font,
) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(OVERLAY)
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(56, 244, WIDTH - 112, 380)
    draw_panel(screen, panel, PANEL, PANEL_BORDER)

    title = title_font.render("GAME OVER", True, TEXT_COLOR)
    score_label = body_font.render("FINAL SCORE", True, MUTED_TEXT)
    score_value = hud_font.render(f"{final_score:05d}", True, ACCENT)
    high_label = body_font.render(f"HIGH SCORE  {high_score:05d}", True, MUTED_TEXT)
    restart = body_font.render("R   restart immediately", True, TEXT_COLOR)
    menu = body_font.render("ENTER   back to menu", True, TEXT_COLOR)
    quit_hint = body_font.render("ESC   quit", True, MUTED_TEXT)

    screen.blit(title, title.get_rect(center=(WIDTH // 2, panel.y + 68)))
    screen.blit(score_label, score_label.get_rect(center=(WIDTH // 2, panel.y + 128)))
    screen.blit(score_value, score_value.get_rect(center=(WIDTH // 2, panel.y + 186)))
    screen.blit(high_label, high_label.get_rect(center=(WIDTH // 2, panel.y + 238)))

    if new_high_score:
        badge = body_font.render("New high score", True, GOOD)
        screen.blit(badge, badge.get_rect(center=(WIDTH // 2, panel.y + 278)))

    screen.blit(restart, restart.get_rect(center=(WIDTH // 2, panel.y + 320)))
    screen.blit(menu, menu.get_rect(center=(WIDTH // 2, panel.y + 352)))
    screen.blit(quit_hint, quit_hint.get_rect(center=(WIDTH // 2, panel.y + 384)))


def update_game(session: GameSession, dt: float, keys: pygame.key.ScancodeWrapper) -> bool:
    base_speed = PLAYER_SPEED * (1.18 if effect_active(session, "overdrive") else 1.0)
    direction = 0
    if keys[pygame.K_LEFT]:
        direction -= 1
    if keys[pygame.K_RIGHT]:
        direction += 1

    session.player_x += direction * base_speed * dt
    session.player_x = clamp(session.player_x, MARGIN, WIDTH - session.player.width - MARGIN)
    session.player.x = int(session.player_x)

    update_effects(session, dt)

    score_multiplier = 2.0 if effect_active(session, "overdrive") else 1.0
    slow_multiplier = 0.62 if effect_active(session, "slow") else 1.0

    session.elapsed_time += dt
    session.score += dt * 22 * score_multiplier

    session.spawn_timer += dt
    spawn_interval = max(0.26, SPAWN_INTERVAL - session.elapsed_time * 0.015)
    spawn_interval *= 1.18 if effect_active(session, "slow") else 1.0
    while session.spawn_timer >= spawn_interval:
        session.enemies.append(spawn_enemy(session.elapsed_time))
        session.spawn_timer -= spawn_interval
        if session.elapsed_time > 32 and random.random() < min(0.28, session.elapsed_time / 180):
            session.enemies.append(spawn_enemy(session.elapsed_time + 8))

    session.powerup_timer += dt
    if session.powerup_timer >= session.next_powerup_spawn and len(session.powerups) < 2:
        session.powerups.append(spawn_powerup())
        session.powerup_timer = 0.0
        session.next_powerup_spawn = random.uniform(10.0, 16.0)

    dodged_enemies = 0
    remaining_enemies: list[Enemy] = []
    for enemy in session.enemies:
        enemy.speed_y += dt * 8
        original_speed_y = enemy.speed_y
        enemy.speed_y *= slow_multiplier
        current_speed_x = enemy.speed_x
        enemy.speed_x *= slow_multiplier
        update_enemy(enemy, session, dt)
        enemy.speed_y = original_speed_y
        enemy.speed_x = current_speed_x

        if enemy.rect.top <= HEIGHT + 80:
            remaining_enemies.append(enemy)
        else:
            dodged_enemies += 1

    session.enemies = remaining_enemies
    session.score += dodged_enemies * 7 * score_multiplier

    remaining_powerups: list[PowerUp] = []
    for powerup in session.powerups:
        update_powerup(powerup, dt)
        if powerup.rect.top <= HEIGHT + 40:
            remaining_powerups.append(powerup)
    session.powerups = remaining_powerups

    collected: list[PowerUp] = []
    for powerup in session.powerups:
        if powerup.rect.colliderect(session.player):
            collected.append(powerup)

    for powerup in collected:
        apply_powerup(session, powerup.kind)

    if collected:
        session.powerups = [powerup for powerup in session.powerups if powerup not in collected]

    collisions = [enemy for enemy in session.enemies if enemy.rect.colliderect(session.player)]
    if collisions and effect_active(session, "shield"):
        del session.effects["shield"]
        session.enemies = [enemy for enemy in session.enemies if enemy not in collisions]
        session.score += 35
        collisions = []

    return bool(collisions)


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Dodge Squares")

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    title_font = pygame.font.SysFont("arial", 62, bold=True)
    hud_font = pygame.font.SysFont("arial", 62, bold=True)
    body_font = pygame.font.SysFont("arial", 28, bold=True)
    marker_font = pygame.font.SysFont("arial", 24, bold=True)

    high_score = load_high_score()
    state = STATE_MENU
    session: GameSession | None = None
    final_score = 0
    new_high_score = False
    scene_time = 0.0
    running = True

    while running:
        dt = clock.tick(FPS) / 1000.0
        scene_time += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif state == STATE_MENU and event.key == pygame.K_RETURN:
                    session = create_session()
                    state = STATE_PLAYING
                    new_high_score = False
                elif state == STATE_PLAYING and event.key == pygame.K_p:
                    state = STATE_PAUSED
                elif state == STATE_PAUSED and event.key == pygame.K_p:
                    state = STATE_PLAYING
                elif state == STATE_GAME_OVER and event.key == pygame.K_r:
                    session = create_session()
                    state = STATE_PLAYING
                    new_high_score = False
                elif state == STATE_GAME_OVER and event.key == pygame.K_RETURN:
                    state = STATE_MENU

        keys = pygame.key.get_pressed()

        if state == STATE_PLAYING and session is not None:
            did_collide = update_game(session, dt, keys)
            if did_collide:
                final_score = int(session.score)
                if final_score > high_score:
                    high_score = final_score
                    save_high_score(high_score)
                    new_high_score = True
                else:
                    new_high_score = False
                state = STATE_GAME_OVER

        draw_background(screen, scene_time, session)

        if state in {STATE_PLAYING, STATE_PAUSED, STATE_GAME_OVER} and session is not None:
            for powerup in session.powerups:
                draw_powerup(screen, powerup, marker_font)

            for enemy in session.enemies:
                draw_enemy(screen, enemy, marker_font)

            draw_player(screen, session.player, session)
            draw_hud(screen, session, high_score, hud_font, body_font)

        if state == STATE_MENU:
            draw_menu(screen, high_score, title_font, hud_font, body_font, marker_font, scene_time)
        elif state == STATE_PAUSED:
            draw_pause_overlay(screen, title_font, body_font)
        elif state == STATE_GAME_OVER:
            draw_game_over(
                screen,
                final_score,
                high_score,
                new_high_score,
                title_font,
                hud_font,
                body_font,
            )

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
