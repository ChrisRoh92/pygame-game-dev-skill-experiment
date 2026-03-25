import json
import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path

import pygame


WIDTH = 540
HEIGHT = 960
FPS = 60

BG_TOP = (18, 22, 35)
BG_BOTTOM = (8, 11, 18)
GRID = (40, 47, 70)
PANEL = (12, 16, 28)
TEXT_COLOR = (244, 247, 255)
MUTED_TEXT = (157, 168, 193)
ACCENT = (80, 245, 255)
ACCENT_GLOW = (140, 255, 255)
WARNING = (255, 98, 66)
WARNING_GLOW = (255, 160, 124)
AMBER = (255, 195, 80)
LIME = (152, 255, 120)

PLAYER_COLOR = ACCENT
PLAYER_GLOW = ACCENT_GLOW

PLAYER_WIDTH = 132
PLAYER_HEIGHT = 28
PLAYER_SPEED = 540
PLAYER_Y = HEIGHT - 120
PLAYER_MARGIN = 24

ENEMY_MIN_SIZE = 58
ENEMY_MAX_SIZE = 108
INITIAL_SPAWN_INTERVAL = 0.84
MIN_SPAWN_INTERVAL = 0.20
INITIAL_ENEMY_SPEED = 260
MAX_ENEMY_SPEED = 820
DIFFICULTY_RAMP_TIME = 75.0

POWERUP_SIZE = 44
POWERUP_SPEED = 220
POWERUP_INTERVAL_RANGE = (7.0, 11.0)
POWERUP_DURATIONS = {"shield": 6.0, "slow": 5.0}

STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_GAME_OVER = "game_over"

HIGH_SCORE_FILE = Path(__file__).with_name("high_score.json")

ENEMY_COLORS = {
    "dive": ((255, 98, 66), (255, 160, 124)),
    "weave": ((255, 195, 80), (255, 228, 148)),
    "hunter": ((152, 255, 120), (206, 255, 188)),
}

POWERUP_STYLES = {
    "shield": {"label": "SHIELD", "color": ACCENT, "glow": ACCENT_GLOW, "icon": "S"},
    "slow": {"label": "TIME WARP", "color": AMBER, "glow": (255, 232, 172), "icon": "T"},
}


@dataclass
class Enemy:
    rect: pygame.Rect
    x: float
    y: float
    speed: float
    behavior: str
    drift: float = 0.0
    origin_x: float = 0.0
    wave_phase: float = 0.0
    wave_speed: float = 0.0
    wave_amplitude: float = 0.0
    tracking: float = 0.0


@dataclass
class PowerUp:
    rect: pygame.Rect
    x: float
    y: float
    speed: float
    kind: str
    pulse: float = 0.0


class DodgeSquaresGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Neon Dodge")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.score_font = pygame.font.Font(None, 84)
        self.ui_font = pygame.font.Font(None, 36)
        self.title_font = pygame.font.Font(None, 106)
        self.subtitle_font = pygame.font.Font(None, 52)
        self.running = True
        self.background_scroll = 0.0
        self.prompt_timer = 0.0
        self.high_score = self.load_high_score()
        self.state = STATE_MENU
        self.new_high_score = False
        self.reset_run()

    def load_high_score(self) -> int:
        try:
            data = json.loads(HIGH_SCORE_FILE.read_text(encoding="utf-8"))
            return max(0, int(data.get("high_score", 0)))
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return 0

    def save_high_score(self) -> None:
        try:
            HIGH_SCORE_FILE.write_text(
                json.dumps({"high_score": self.high_score}, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def reset_run(self) -> None:
        self.player = pygame.Rect(
            (WIDTH - PLAYER_WIDTH) // 2,
            PLAYER_Y,
            PLAYER_WIDTH,
            PLAYER_HEIGHT,
        )
        self.enemies: list[Enemy] = []
        self.powerups: list[PowerUp] = []
        self.active_effects: dict[str, float] = {"shield": 0.0, "slow": 0.0}
        self.spawn_timer = 0.0
        self.powerup_timer = random.uniform(*POWERUP_INTERVAL_RANGE)
        self.elapsed_time = 0.0
        self.score_float = 0.0
        self.score = 0
        self.difficulty_progress = 0.0
        self.flash_timer = 0.0
        self.state = STATE_MENU
        self.new_high_score = False

    def start_game(self) -> None:
        self.reset_run()
        self.state = STATE_PLAYING

    def enter_game_over(self) -> None:
        previous_high = self.high_score
        if self.score > self.high_score:
            self.high_score = self.score
            self.save_high_score()
        self.new_high_score = self.score > previous_high
        self.state = STATE_GAME_OVER

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            self.handle_events()
            self.update(dt)
            self.draw()

        if self.score > self.high_score:
            self.high_score = self.score
            self.save_high_score()

        pygame.quit()
        sys.exit()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_RETURN:
                    if self.state == STATE_MENU:
                        self.start_game()
                    elif self.state == STATE_GAME_OVER:
                        self.start_game()
                elif event.key == pygame.K_p and self.state in {STATE_PLAYING, STATE_PAUSED}:
                    self.state = STATE_PAUSED if self.state == STATE_PLAYING else STATE_PLAYING
                elif event.key == pygame.K_m and self.state in {STATE_PAUSED, STATE_GAME_OVER}:
                    self.reset_run()

    def update(self, dt: float) -> None:
        self.prompt_timer += dt
        background_speed = 150 if self.state == STATE_PLAYING else 70
        if self.active_effects["slow"] > 0 and self.state == STATE_PLAYING:
            background_speed *= 0.6
        self.background_scroll = (self.background_scroll + background_speed * dt) % 140

        if self.state != STATE_PLAYING:
            return

        keys = pygame.key.get_pressed()
        move_direction = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
        self.player.x += int(move_direction * PLAYER_SPEED * dt)
        self.player.x = max(
            PLAYER_MARGIN,
            min(WIDTH - self.player.width - PLAYER_MARGIN, self.player.x),
        )

        self.elapsed_time += dt
        self.score_float += dt * 10
        self.score = int(self.score_float)
        self.difficulty_progress = min(self.elapsed_time / DIFFICULTY_RAMP_TIME, 1.0)
        base_spawn_interval = INITIAL_SPAWN_INTERVAL - (
            INITIAL_SPAWN_INTERVAL - MIN_SPAWN_INTERVAL
        ) * self.difficulty_progress
        base_enemy_speed = INITIAL_ENEMY_SPEED + (
            MAX_ENEMY_SPEED - INITIAL_ENEMY_SPEED
        ) * self.difficulty_progress

        spawn_interval = base_spawn_interval
        enemy_speed_modifier = 1.0
        if self.active_effects["slow"] > 0:
            spawn_interval *= 1.18
            enemy_speed_modifier = 0.62

        self.spawn_timer += dt
        while self.spawn_timer >= spawn_interval:
            self.spawn_timer -= spawn_interval
            self.spawn_enemy(base_enemy_speed)

        self.powerup_timer -= dt
        if self.powerup_timer <= 0:
            self.spawn_powerup()
            self.powerup_timer = random.uniform(*POWERUP_INTERVAL_RANGE)

        self.update_enemies(dt, enemy_speed_modifier)
        self.update_powerups(dt)
        self.update_effect_timers(dt)
        self.resolve_collisions()

        self.flash_timer = max(0.0, self.flash_timer - dt)

    def update_enemies(self, dt: float, speed_modifier: float) -> None:
        for enemy in self.enemies:
            enemy.y += enemy.speed * speed_modifier * dt

            if enemy.behavior == "dive":
                enemy.x += enemy.drift * dt
                if enemy.x <= PLAYER_MARGIN or enemy.x >= WIDTH - enemy.rect.width - PLAYER_MARGIN:
                    enemy.drift *= -1
                    enemy.x = max(
                        PLAYER_MARGIN,
                        min(WIDTH - enemy.rect.width - PLAYER_MARGIN, enemy.x),
                    )
            elif enemy.behavior == "weave":
                enemy.wave_phase += enemy.wave_speed * dt
                enemy.x = enemy.origin_x + math.sin(enemy.wave_phase) * enemy.wave_amplitude
                enemy.x = max(
                    PLAYER_MARGIN,
                    min(WIDTH - enemy.rect.width - PLAYER_MARGIN, enemy.x),
                )
            elif enemy.behavior == "hunter":
                target_x = self.player.centerx - enemy.rect.width / 2
                enemy.x += (target_x - enemy.x) * enemy.tracking * dt
                enemy.x = max(
                    PLAYER_MARGIN,
                    min(WIDTH - enemy.rect.width - PLAYER_MARGIN, enemy.x),
                )

            enemy.rect.x = int(enemy.x)
            enemy.rect.y = int(enemy.y)

        self.enemies = [
            enemy for enemy in self.enemies if enemy.rect.top <= HEIGHT + enemy.rect.height
        ]

    def update_powerups(self, dt: float) -> None:
        for powerup in self.powerups:
            powerup.y += powerup.speed * dt
            powerup.pulse += dt * 5
            powerup.rect.x = int(powerup.x)
            powerup.rect.y = int(powerup.y)

        self.powerups = [
            powerup for powerup in self.powerups if powerup.rect.top <= HEIGHT + POWERUP_SIZE
        ]

    def update_effect_timers(self, dt: float) -> None:
        for name, remaining in self.active_effects.items():
            self.active_effects[name] = max(0.0, remaining - dt)

    def resolve_collisions(self) -> None:
        collected = [powerup for powerup in self.powerups if powerup.rect.colliderect(self.player)]
        if collected:
            for powerup in collected:
                self.apply_powerup(powerup.kind)
                self.score_float += 15
            self.powerups = [powerup for powerup in self.powerups if powerup not in collected]

        collided = [enemy for enemy in self.enemies if enemy.rect.colliderect(self.player)]
        if not collided:
            return

        if self.active_effects["shield"] > 0:
            self.active_effects["shield"] = 0.0
            self.enemies = [enemy for enemy in self.enemies if enemy not in collided]
            self.flash_timer = 0.18
            return

        self.enter_game_over()

    def apply_powerup(self, kind: str) -> None:
        self.active_effects[kind] = max(
            self.active_effects[kind],
            POWERUP_DURATIONS[kind],
        )
        self.flash_timer = 0.10

    def spawn_enemy(self, base_speed: float) -> None:
        roll = random.random()
        weave_threshold = 0.20 + 0.22 * self.difficulty_progress
        hunter_threshold = 0.42 + 0.26 * self.difficulty_progress
        if roll < weave_threshold:
            behavior = "weave"
        elif roll < hunter_threshold:
            behavior = "hunter"
        else:
            behavior = "dive"

        size = random.randint(ENEMY_MIN_SIZE, ENEMY_MAX_SIZE)
        x = random.randint(PLAYER_MARGIN, WIDTH - size - PLAYER_MARGIN)
        speed = base_speed * random.uniform(0.92, 1.14)
        if behavior == "weave":
            speed *= 0.94
        elif behavior == "hunter":
            speed *= 0.86

        enemy = Enemy(
            rect=pygame.Rect(x, -size, size, size),
            x=float(x),
            y=float(-size),
            speed=speed,
            behavior=behavior,
            drift=random.uniform(-130, 130),
            origin_x=float(x),
            wave_phase=random.uniform(0, math.tau),
            wave_speed=random.uniform(3.0, 4.5),
            wave_amplitude=random.uniform(50, 120),
            tracking=random.uniform(1.2, 2.2),
        )
        self.enemies.append(enemy)

    def spawn_powerup(self) -> None:
        kind = random.choice(tuple(POWERUP_STYLES))
        size = POWERUP_SIZE
        x = random.randint(PLAYER_MARGIN + 12, WIDTH - size - PLAYER_MARGIN - 12)
        self.powerups.append(
            PowerUp(
                rect=pygame.Rect(x, -size, size, size),
                x=float(x),
                y=float(-size),
                speed=POWERUP_SPEED,
                kind=kind,
                pulse=random.uniform(0, math.tau),
            )
        )

    def draw(self) -> None:
        self.draw_background()

        if self.state in {STATE_PLAYING, STATE_PAUSED, STATE_GAME_OVER}:
            self.draw_powerups()
            self.draw_enemies()
            self.draw_player()
            self.draw_hud()

        if self.state == STATE_MENU:
            self.draw_menu()
        elif self.state == STATE_PAUSED:
            self.draw_pause_overlay()
        elif self.state == STATE_GAME_OVER:
            self.draw_game_over()

        pygame.display.flip()

    def draw_background(self) -> None:
        for y in range(HEIGHT):
            blend = y / HEIGHT
            color = (
                int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * blend),
                int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * blend),
                int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * blend),
            )
            pygame.draw.line(self.screen, color, (0, y), (WIDTH, y))

        lane_width = WIDTH // 3
        for lane in range(1, 3):
            x = lane * lane_width
            pygame.draw.line(self.screen, GRID, (x, 0), (x, HEIGHT), 3)

        for y in range(-140, HEIGHT + 140, 140):
            line_y = int(y + self.background_scroll)
            pygame.draw.line(self.screen, GRID, (28, line_y), (WIDTH - 28, line_y), 2)

        if self.active_effects["slow"] > 0 and self.state == STATE_PLAYING:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((255, 210, 110, 34))
            self.screen.blit(overlay, (0, 0))

        if self.flash_timer > 0:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            alpha = int(120 * (self.flash_timer / 0.18))
            overlay.fill((255, 255, 255, alpha))
            self.screen.blit(overlay, (0, 0))

    def draw_player(self) -> None:
        glow_rect = self.player.inflate(18, 18)
        pygame.draw.rect(self.screen, PLAYER_GLOW, glow_rect, border_radius=20)
        pygame.draw.rect(self.screen, PLAYER_COLOR, self.player, border_radius=14)

        if self.active_effects["shield"] > 0:
            shield_rect = self.player.inflate(44, 34)
            pygame.draw.rect(self.screen, ACCENT_GLOW, shield_rect, width=4, border_radius=26)
            inner_rect = self.player.inflate(66, 52)
            pygame.draw.rect(self.screen, ACCENT, inner_rect, width=2, border_radius=34)

    def draw_enemies(self) -> None:
        for enemy in self.enemies:
            color, glow = ENEMY_COLORS[enemy.behavior]
            glow_rect = enemy.rect.inflate(14, 14)
            pygame.draw.rect(self.screen, glow, glow_rect, border_radius=18)
            pygame.draw.rect(self.screen, color, enemy.rect, border_radius=14)

            if enemy.behavior == "dive":
                stripe = pygame.Rect(enemy.rect.centerx - 6, enemy.rect.top + 12, 12, enemy.rect.height - 24)
                pygame.draw.rect(self.screen, PANEL, stripe, border_radius=6)
            elif enemy.behavior == "weave":
                points = [
                    (enemy.rect.left + 14, enemy.rect.centery),
                    (enemy.rect.left + enemy.rect.width * 0.36, enemy.rect.top + 16),
                    (enemy.rect.left + enemy.rect.width * 0.64, enemy.rect.bottom - 16),
                    (enemy.rect.right - 14, enemy.rect.centery),
                ]
                pygame.draw.lines(self.screen, PANEL, False, points, 4)
            elif enemy.behavior == "hunter":
                eye = pygame.Rect(enemy.rect.left + 16, enemy.rect.centery - 8, enemy.rect.width - 32, 16)
                pygame.draw.rect(self.screen, PANEL, eye, border_radius=8)

    def draw_powerups(self) -> None:
        for powerup in self.powerups:
            style = POWERUP_STYLES[powerup.kind]
            pulse = 1.0 + math.sin(powerup.pulse) * 0.10
            size = int(POWERUP_SIZE * pulse)
            rect = pygame.Rect(0, 0, size, size)
            rect.center = powerup.rect.center
            glow_rect = rect.inflate(14, 14)
            pygame.draw.ellipse(self.screen, style["glow"], glow_rect)
            pygame.draw.ellipse(self.screen, style["color"], rect)
            icon = self.ui_font.render(style["icon"], True, PANEL)
            icon_rect = icon.get_rect(center=rect.center)
            self.screen.blit(icon, icon_rect)

    def draw_hud(self) -> None:
        score_label = self.score_font.render(f"{self.score:04}", True, TEXT_COLOR)
        score_rect = score_label.get_rect(center=(WIDTH // 2, 74))
        self.screen.blit(score_label, score_rect)

        display_high_score = max(self.high_score, self.score)
        high_label = self.ui_font.render(f"HI {display_high_score:04}", True, MUTED_TEXT)
        self.screen.blit(high_label, (34, 34))

        threat_level = 1 + int(self.difficulty_progress * 9)
        threat_label = self.ui_font.render(f"THREAT {threat_level:02}", True, MUTED_TEXT)
        threat_rect = threat_label.get_rect(topright=(WIDTH - 34, 34))
        self.screen.blit(threat_label, threat_rect)

        subtitle = self.ui_font.render("SURVIVE THE TRAFFIC", True, MUTED_TEXT)
        subtitle_rect = subtitle.get_rect(center=(WIDTH // 2, 116))
        self.screen.blit(subtitle, subtitle_rect)

        active = [(name, timer) for name, timer in self.active_effects.items() if timer > 0]
        for index, (name, timer) in enumerate(active):
            style = POWERUP_STYLES[name]
            pill = pygame.Rect(34, 150 + index * 52, 220, 40)
            pygame.draw.rect(self.screen, PANEL, pill, border_radius=18)
            pygame.draw.rect(self.screen, style["color"], pill, width=3, border_radius=18)
            label = self.ui_font.render(
                f"{style['label']} {timer:0.1f}s",
                True,
                TEXT_COLOR,
            )
            label_rect = label.get_rect(center=pill.center)
            self.screen.blit(label, label_rect)

        controls = self.ui_font.render("ARROWS MOVE   P PAUSE   ESC QUIT", True, MUTED_TEXT)
        self.screen.blit(controls, (28, HEIGHT - 52))

    def draw_menu(self) -> None:
        panel = pygame.Rect(34, 74, WIDTH - 68, HEIGHT - 148)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=30)
        pygame.draw.rect(self.screen, ACCENT, panel, width=3, border_radius=30)

        title = self.title_font.render("NEON", True, TEXT_COLOR)
        title_rect = title.get_rect(center=(WIDTH // 2, panel.top + 110))
        self.screen.blit(title, title_rect)

        subtitle = self.title_font.render("DODGE", True, ACCENT)
        subtitle_rect = subtitle.get_rect(center=(WIDTH // 2, panel.top + 190))
        self.screen.blit(subtitle, subtitle_rect)

        pitch = self.subtitle_font.render("MOVE -> EVADE -> SCORE -> REPEAT", True, MUTED_TEXT)
        pitch_rect = pitch.get_rect(center=(WIDTH // 2, panel.top + 260))
        self.screen.blit(pitch, pitch_rect)

        info_lines = [
            "ENEMIES: DIVE / WEAVE / HUNTER",
            "POWER-UPS: SHIELD / TIME WARP",
            f"HIGH SCORE {self.high_score:04}",
            "ENTER STARTS A RUN",
            "P PAUSES DURING PLAY",
        ]
        for index, text in enumerate(info_lines):
            label = self.ui_font.render(text, True, TEXT_COLOR if index < 2 else MUTED_TEXT)
            label_rect = label.get_rect(center=(WIDTH // 2, panel.top + 352 + index * 52))
            self.screen.blit(label, label_rect)

        prompt_visible = int(self.prompt_timer * 3) % 2 == 0
        if prompt_visible:
            prompt = self.subtitle_font.render("PRESS ENTER", True, AMBER)
            prompt_rect = prompt.get_rect(center=(WIDTH // 2, panel.bottom - 90))
            self.screen.blit(prompt, prompt_rect)

    def draw_pause_overlay(self) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((6, 8, 14, 165))
        self.screen.blit(overlay, (0, 0))

        title = self.title_font.render("PAUSED", True, TEXT_COLOR)
        title_rect = title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 60))
        self.screen.blit(title, title_rect)

        prompt = self.ui_font.render("PRESS P TO RESUME   M FOR MENU", True, MUTED_TEXT)
        prompt_rect = prompt.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 18))
        self.screen.blit(prompt, prompt_rect)

    def draw_game_over(self) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((6, 8, 14, 175))
        self.screen.blit(overlay, (0, 0))

        panel = pygame.Rect(44, HEIGHT // 2 - 190, WIDTH - 88, 340)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=28)
        pygame.draw.rect(self.screen, WARNING, panel, width=4, border_radius=28)

        title = self.title_font.render("GAME OVER", True, TEXT_COLOR)
        title_rect = title.get_rect(center=(WIDTH // 2, panel.top + 76))
        self.screen.blit(title, title_rect)

        score_text = self.subtitle_font.render(f"FINAL SCORE {self.score:04}", True, TEXT_COLOR)
        score_rect = score_text.get_rect(center=(WIDTH // 2, panel.top + 152))
        self.screen.blit(score_text, score_rect)

        high_text = self.ui_font.render(f"HIGH SCORE {self.high_score:04}", True, MUTED_TEXT)
        high_rect = high_text.get_rect(center=(WIDTH // 2, panel.top + 206))
        self.screen.blit(high_text, high_rect)

        if self.new_high_score:
            banner = self.ui_font.render("NEW RECORD", True, AMBER)
            banner_rect = banner.get_rect(center=(WIDTH // 2, panel.top + 246))
            self.screen.blit(banner, banner_rect)

        prompt = self.ui_font.render("ENTER RESTARTS   M MENU   ESC QUITS", True, MUTED_TEXT)
        prompt_rect = prompt.get_rect(center=(WIDTH // 2, panel.bottom - 54))
        self.screen.blit(prompt, prompt_rect)


if __name__ == "__main__":
    DodgeSquaresGame().run()
