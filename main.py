import json
import math
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

from settings import (
    ACCENT_COLOR,
    BACKGROUND_COLOR,
    ENEMY_COLOR_STRAIGHT,
    ENEMY_COLOR_TRACKER,
    ENEMY_COLOR_ZIGZAG,
    ENEMY_SIZE_MAX,
    ENEMY_SIZE_MIN,
    ENEMY_SPEED_MAX,
    ENEMY_SPEED_MIN,
    ENEMY_SPEED_RAMP,
    FPS,
    GRID_COLOR,
    HIGH_SCORE_FILE,
    HUD_SIDE_MARGIN,
    HUD_TOP_MARGIN,
    LANE_COLOR,
    OVERLAY_COLOR,
    PANEL_COLOR,
    PLAYER_BOTTOM_MARGIN,
    PLAYER_COLOR,
    PLAYER_HEIGHT,
    PLAYER_SHIELD_COLOR,
    PLAYER_SPEED,
    PLAYER_WIDTH,
    POWERUP_FALL_SPEED,
    POWERUP_SHIELD_COLOR,
    POWERUP_SHIELD_DURATION,
    POWERUP_SIZE,
    POWERUP_SLOW_TIME_COLOR,
    POWERUP_SLOW_TIME_DURATION,
    POWERUP_SPAWN_MAX,
    POWERUP_SPAWN_MIN,
    SCORE_RATE,
    SLOW_TIME_FACTOR,
    SLOW_TIME_TINT,
    SPAWN_ACCELERATION,
    SPAWN_INTERVAL_MIN,
    SPAWN_INTERVAL_START,
    STAR_COLOR,
    STAR_COUNT,
    STAR_SPEED_MAX,
    STAR_SPEED_MIN,
    SUBTEXT_COLOR,
    TEXT_COLOR,
    WINDOW_HEIGHT,
    WINDOW_TITLE,
    WINDOW_WIDTH,
)


MENU = "menu"
PLAYING = "playing"
PAUSED = "paused"
GAME_OVER = "game_over"

ENEMY_STRAIGHT = "straight"
ENEMY_ZIGZAG = "zigzag"
ENEMY_TRACKER = "tracker"

POWERUP_SHIELD = "shield"
POWERUP_SLOW_TIME = "slow_time"

POWERUP_LABELS = {
    POWERUP_SHIELD: "Shield",
    POWERUP_SLOW_TIME: "Time Warp",
}

POWERUP_DURATIONS = {
    POWERUP_SHIELD: POWERUP_SHIELD_DURATION,
    POWERUP_SLOW_TIME: POWERUP_SLOW_TIME_DURATION,
}

POWERUP_COLORS = {
    POWERUP_SHIELD: POWERUP_SHIELD_COLOR,
    POWERUP_SLOW_TIME: POWERUP_SLOW_TIME_COLOR,
}


@dataclass
class Enemy:
    rect: pygame.Rect
    x: float
    y: float
    base_speed: float
    behavior: str
    color: tuple[int, int, int]
    origin_x: float
    drift_amplitude: float = 0.0
    drift_frequency: float = 0.0
    phase: float = 0.0
    lateral_speed: float = 0.0
    lifetime: float = 0.0

    def update(self, dt: float, player_rect: pygame.Rect, speed_multiplier: float) -> None:
        self.lifetime += dt
        self.y += self.base_speed * speed_multiplier * dt

        if self.behavior == ENEMY_ZIGZAG:
            self.x = self.origin_x + math.sin(
                self.lifetime * self.drift_frequency + self.phase
            ) * self.drift_amplitude
        elif self.behavior == ENEMY_TRACKER:
            target_x = player_rect.centerx - self.rect.width / 2
            if target_x > self.x:
                self.x = min(self.x + self.lateral_speed * dt, target_x)
            else:
                self.x = max(self.x - self.lateral_speed * dt, target_x)

        self.x = max(0.0, min(self.x, WINDOW_WIDTH - self.rect.width))
        self.rect.topleft = (round(self.x), round(self.y))


@dataclass
class PowerUp:
    rect: pygame.Rect
    x: float
    y: float
    kind: str
    speed: float
    spin: float = 0.0

    def update(self, dt: float) -> None:
        self.spin += dt
        self.y += self.speed * dt
        self.rect.topleft = (round(self.x), round(self.y))


class DodgeSquaresGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.score_font = pygame.font.SysFont("arial", 46, bold=True)
        self.label_font = pygame.font.SysFont("arial", 24, bold=True)
        self.message_font = pygame.font.SysFont("arial", 68, bold=True)
        self.small_font = pygame.font.SysFont("arial", 28, bold=True)
        self.micro_font = pygame.font.SysFont("arial", 22, bold=True)
        self.high_score_path = Path(__file__).with_name(HIGH_SCORE_FILE)
        self.high_score = self.load_high_score()
        self.high_score_dirty = False
        self.stars = self.create_starfield()
        self.final_score = 0
        self.state = MENU
        self.reset_run_data()

    def create_starfield(self) -> list[dict[str, float]]:
        stars: list[dict[str, float]] = []
        for _ in range(STAR_COUNT):
            stars.append(
                {
                    "x": random.uniform(0, WINDOW_WIDTH),
                    "y": random.uniform(0, WINDOW_HEIGHT),
                    "speed": random.uniform(STAR_SPEED_MIN, STAR_SPEED_MAX),
                    "size": random.uniform(1.0, 3.2),
                }
            )
        return stars

    def load_high_score(self) -> int:
        try:
            payload = json.loads(self.high_score_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return 0
        return max(0, int(payload.get("high_score", 0)))

    def save_high_score(self) -> None:
        if not self.high_score_dirty:
            return
        payload = {"high_score": self.high_score}
        try:
            self.high_score_path.write_text(json.dumps(payload), encoding="utf-8")
        except OSError:
            return
        self.high_score_dirty = False

    def remember_high_score(self, score: int) -> None:
        if score > self.high_score:
            self.high_score = score
            self.high_score_dirty = True

    def reset_run_data(self) -> None:
        player_x = (WINDOW_WIDTH - PLAYER_WIDTH) / 2
        player_y = WINDOW_HEIGHT - PLAYER_BOTTOM_MARGIN - PLAYER_HEIGHT
        self.player = pygame.Rect(round(player_x), round(player_y), PLAYER_WIDTH, PLAYER_HEIGHT)
        self.player_x = player_x
        self.enemies: list[Enemy] = []
        self.powerups: list[PowerUp] = []
        self.active_powerups: dict[str, float] = {}
        self.spawn_timer = 0.0
        self.powerup_spawn_timer = 0.0
        self.next_powerup_spawn = random.uniform(POWERUP_SPAWN_MIN, POWERUP_SPAWN_MAX)
        self.survival_time = 0.0
        self.flash_timer = 0.0
        self.final_score = 0

    def start_game(self) -> None:
        self.reset_run_data()
        self.state = PLAYING

    @property
    def current_score(self) -> int:
        if self.state == GAME_OVER:
            return self.final_score
        return int(self.survival_time * SCORE_RATE)

    @property
    def difficulty_level(self) -> int:
        return 1 + int(self.survival_time // 12)

    @property
    def enemy_speed_multiplier(self) -> float:
        return 1.0 + self.survival_time * ENEMY_SPEED_RAMP

    @property
    def spawn_interval(self) -> float:
        return max(
            SPAWN_INTERVAL_MIN,
            SPAWN_INTERVAL_START - self.survival_time * SPAWN_ACCELERATION,
        )

    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            running = self.handle_events()
            self.update_background(dt)
            if self.state == PLAYING:
                self.update(dt)
            self.draw()

        self.save_high_score()
        pygame.quit()

    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.remember_high_score(self.current_score)
                self.save_high_score()
                return False
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE:
                self.remember_high_score(self.current_score)
                self.save_high_score()
                return False
            if event.key == pygame.K_RETURN and self.state in {MENU, GAME_OVER}:
                self.start_game()
                continue
            if event.key == pygame.K_p and self.state in {PLAYING, PAUSED}:
                self.state = PAUSED if self.state == PLAYING else PLAYING
                continue
        return True

    def update_background(self, dt: float) -> None:
        for star in self.stars:
            star["y"] += star["speed"] * dt
            if star["y"] > WINDOW_HEIGHT:
                star["y"] = -4
                star["x"] = random.uniform(0, WINDOW_WIDTH)
                star["speed"] = random.uniform(STAR_SPEED_MIN, STAR_SPEED_MAX)
                star["size"] = random.uniform(1.0, 3.2)

    def update(self, dt: float) -> None:
        self.survival_time += dt
        self.remember_high_score(self.current_score)
        self.update_powerup_timers(dt)
        self.move_player(dt)
        self.spawn_enemies(dt)
        self.spawn_powerups(dt)
        self.update_enemies(dt)
        self.update_powerups(dt)
        self.collect_powerups()
        self.check_collisions()

    def update_powerup_timers(self, dt: float) -> None:
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        expired: list[str] = []
        for kind, time_left in self.active_powerups.items():
            new_time = time_left - dt
            if new_time <= 0:
                expired.append(kind)
            else:
                self.active_powerups[kind] = new_time

        for kind in expired:
            del self.active_powerups[kind]

    def move_player(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        direction = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction += 1

        self.player_x += direction * PLAYER_SPEED * dt
        self.player_x = max(0.0, min(self.player_x, WINDOW_WIDTH - PLAYER_WIDTH))
        self.player.x = round(self.player_x)

    def spawn_enemies(self, dt: float) -> None:
        self.spawn_timer += dt
        interval = self.spawn_interval
        while self.spawn_timer >= interval:
            self.spawn_timer -= interval
            self.enemies.append(self.create_enemy())

    def choose_enemy_behavior(self) -> str:
        if self.survival_time < 12:
            weights = [70, 20, 10]
        elif self.survival_time < 28:
            weights = [45, 30, 25]
        else:
            weights = [25, 35, 40]
        return random.choices(
            [ENEMY_STRAIGHT, ENEMY_ZIGZAG, ENEMY_TRACKER],
            weights=weights,
            k=1,
        )[0]

    def create_enemy(self) -> Enemy:
        size = random.randint(ENEMY_SIZE_MIN, ENEMY_SIZE_MAX)
        x = random.uniform(0, WINDOW_WIDTH - size)
        y = -size - random.uniform(30, 180)
        base_speed = random.uniform(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX)
        behavior = self.choose_enemy_behavior()
        color = ENEMY_COLOR_STRAIGHT
        drift_amplitude = 0.0
        drift_frequency = 0.0
        phase = random.uniform(0, math.tau)
        lateral_speed = 0.0

        if behavior == ENEMY_ZIGZAG:
            color = ENEMY_COLOR_ZIGZAG
            drift_amplitude = random.uniform(34, 88)
            drift_frequency = random.uniform(2.6, 4.2)
        elif behavior == ENEMY_TRACKER:
            color = ENEMY_COLOR_TRACKER
            lateral_speed = random.uniform(120, 240) + self.survival_time * 2.5

        rect = pygame.Rect(round(x), round(y), size, size)
        return Enemy(
            rect=rect,
            x=x,
            y=y,
            base_speed=base_speed,
            behavior=behavior,
            color=color,
            origin_x=x,
            drift_amplitude=drift_amplitude,
            drift_frequency=drift_frequency,
            phase=phase,
            lateral_speed=lateral_speed,
        )

    def spawn_powerups(self, dt: float) -> None:
        self.powerup_spawn_timer += dt
        if self.powerup_spawn_timer < self.next_powerup_spawn:
            return

        self.powerup_spawn_timer = 0.0
        self.next_powerup_spawn = random.uniform(POWERUP_SPAWN_MIN, POWERUP_SPAWN_MAX)
        self.powerups.append(self.create_powerup())

    def create_powerup(self) -> PowerUp:
        kind = random.choice([POWERUP_SHIELD, POWERUP_SLOW_TIME])
        x = random.uniform(24, WINDOW_WIDTH - POWERUP_SIZE - 24)
        y = -POWERUP_SIZE - random.uniform(10, 120)
        rect = pygame.Rect(round(x), round(y), POWERUP_SIZE, POWERUP_SIZE)
        return PowerUp(
            rect=rect,
            x=x,
            y=y,
            kind=kind,
            speed=POWERUP_FALL_SPEED,
        )

    def update_enemies(self, dt: float) -> None:
        speed_multiplier = self.enemy_speed_multiplier
        if POWERUP_SLOW_TIME in self.active_powerups:
            speed_multiplier *= SLOW_TIME_FACTOR

        survivors: list[Enemy] = []
        for enemy in self.enemies:
            enemy.update(dt, self.player, speed_multiplier)
            if enemy.rect.top <= WINDOW_HEIGHT + enemy.rect.height:
                survivors.append(enemy)
        self.enemies = survivors

    def update_powerups(self, dt: float) -> None:
        survivors: list[PowerUp] = []
        for powerup in self.powerups:
            powerup.update(dt)
            if powerup.rect.top <= WINDOW_HEIGHT + powerup.rect.height:
                survivors.append(powerup)
        self.powerups = survivors

    def collect_powerups(self) -> None:
        collected: list[PowerUp] = []
        for powerup in self.powerups:
            if powerup.rect.colliderect(self.player):
                collected.append(powerup)
                self.active_powerups[powerup.kind] = (
                    self.active_powerups.get(powerup.kind, 0.0)
                    + POWERUP_DURATIONS[powerup.kind]
                )
                self.flash_timer = 0.18

        if collected:
            self.powerups = [powerup for powerup in self.powerups if powerup not in collected]

    def check_collisions(self) -> None:
        remaining: list[Enemy] = []
        for enemy in self.enemies:
            if not enemy.rect.colliderect(self.player):
                remaining.append(enemy)
                continue

            if POWERUP_SHIELD in self.active_powerups:
                del self.active_powerups[POWERUP_SHIELD]
                self.flash_timer = 0.22
                continue

            self.final_score = self.current_score
            self.remember_high_score(self.final_score)
            self.save_high_score()
            self.state = GAME_OVER
            return

        self.enemies = remaining

    def draw(self) -> None:
        self.screen.fill(BACKGROUND_COLOR)
        self.draw_background()
        self.draw_enemies()
        self.draw_powerups()
        self.draw_player()
        self.draw_hud()

        if self.state == MENU:
            self.draw_menu()
        elif self.state == PAUSED:
            self.draw_pause_overlay()
        elif self.state == GAME_OVER:
            self.draw_game_over()

        pygame.display.flip()

    def draw_background(self) -> None:
        lane_width = WINDOW_WIDTH // 3
        for index in range(3):
            lane_rect = pygame.Rect(index * lane_width, 0, lane_width, WINDOW_HEIGHT)
            if index % 2 == 1:
                pygame.draw.rect(self.screen, LANE_COLOR, lane_rect)

        for star in self.stars:
            pygame.draw.circle(
                self.screen,
                STAR_COLOR,
                (round(star["x"]), round(star["y"])),
                round(star["size"]),
            )

        for index in range(1, 3):
            x = lane_width * index
            pygame.draw.line(self.screen, GRID_COLOR, (x, 0), (x, WINDOW_HEIGHT), width=3)

        for y in range(110, WINDOW_HEIGHT, 150):
            pygame.draw.line(self.screen, GRID_COLOR, (0, y), (WINDOW_WIDTH, y), width=2)

        if POWERUP_SLOW_TIME in self.active_powerups and self.state == PLAYING:
            tint = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            tint.fill(SLOW_TIME_TINT)
            self.screen.blit(tint, (0, 0))

    def draw_player(self) -> None:
        body_rect = self.player.copy()
        pygame.draw.rect(self.screen, PLAYER_COLOR, body_rect, border_radius=10)
        cockpit_rect = body_rect.inflate(-28, -16)
        pygame.draw.rect(self.screen, TEXT_COLOR, cockpit_rect, border_radius=8)

        if POWERUP_SHIELD in self.active_powerups:
            shield_rect = body_rect.inflate(22, 18)
            pygame.draw.ellipse(self.screen, PLAYER_SHIELD_COLOR, shield_rect, width=4)

        if self.flash_timer > 0:
            glow_rect = body_rect.inflate(40, 26)
            glow_surface = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
            alpha = min(180, int(255 * self.flash_timer / 0.22))
            pygame.draw.ellipse(
                glow_surface,
                (*ACCENT_COLOR, alpha),
                glow_surface.get_rect(),
                width=6,
            )
            self.screen.blit(glow_surface, glow_rect.topleft)

    def draw_enemies(self) -> None:
        for enemy in self.enemies:
            pygame.draw.rect(self.screen, enemy.color, enemy.rect, border_radius=12)
            inner_rect = enemy.rect.inflate(-18, -18)
            if enemy.behavior == ENEMY_STRAIGHT:
                pygame.draw.rect(self.screen, TEXT_COLOR, inner_rect, border_radius=8, width=3)
            elif enemy.behavior == ENEMY_ZIGZAG:
                pygame.draw.line(
                    self.screen,
                    TEXT_COLOR,
                    inner_rect.bottomleft,
                    inner_rect.midtop,
                    width=4,
                )
                pygame.draw.line(
                    self.screen,
                    TEXT_COLOR,
                    inner_rect.midtop,
                    inner_rect.bottomright,
                    width=4,
                )
            else:
                pygame.draw.ellipse(self.screen, TEXT_COLOR, inner_rect)
                pupil = inner_rect.inflate(-inner_rect.width // 2, -inner_rect.height // 2)
                pygame.draw.ellipse(self.screen, BACKGROUND_COLOR, pupil)

    def draw_powerups(self) -> None:
        for powerup in self.powerups:
            center = powerup.rect.center
            radius = powerup.rect.width // 2
            color = POWERUP_COLORS[powerup.kind]
            wobble = 1 + math.sin(powerup.spin * 8) * 0.08
            pygame.draw.circle(self.screen, color, center, round(radius * wobble))
            pygame.draw.circle(self.screen, TEXT_COLOR, center, round(radius * 0.68), width=3)
            label = "S" if powerup.kind == POWERUP_SHIELD else "T"
            label_text = self.micro_font.render(label, True, TEXT_COLOR)
            label_rect = label_text.get_rect(center=center)
            self.screen.blit(label_text, label_rect)

    def draw_hud(self) -> None:
        score_label = self.label_font.render("SCORE", True, SUBTEXT_COLOR)
        score_value = self.score_font.render(f"{self.current_score:05d}", True, TEXT_COLOR)
        high_label = self.label_font.render("HIGH", True, SUBTEXT_COLOR)
        high_value = self.score_font.render(f"{self.high_score:05d}", True, TEXT_COLOR)

        left_x = HUD_SIDE_MARGIN
        top_y = HUD_TOP_MARGIN
        self.screen.blit(score_label, (left_x, top_y))
        self.screen.blit(score_value, (left_x, top_y + 24))

        high_rect = high_value.get_rect(topright=(WINDOW_WIDTH - HUD_SIDE_MARGIN, top_y + 24))
        high_label_rect = high_label.get_rect(topright=(WINDOW_WIDTH - HUD_SIDE_MARGIN, top_y))
        self.screen.blit(high_label, high_label_rect)
        self.screen.blit(high_value, high_rect)

        level_text = self.small_font.render(
            f"Threat Level {self.difficulty_level}",
            True,
            ACCENT_COLOR,
        )
        self.screen.blit(level_text, (HUD_SIDE_MARGIN, top_y + 90))

        if self.state == MENU:
            hint = "ENTER start"
        elif self.state == PAUSED:
            hint = "P resume"
        elif self.state == GAME_OVER:
            hint = "ENTER restart"
        else:
            hint = "P pause"
        hint_text = self.small_font.render(hint, True, SUBTEXT_COLOR)
        hint_rect = hint_text.get_rect(topright=(WINDOW_WIDTH - HUD_SIDE_MARGIN, top_y + 96))
        self.screen.blit(hint_text, hint_rect)

        badge_y = top_y + 140
        if not self.active_powerups:
            inactive_text = self.micro_font.render("Power-ups: none", True, SUBTEXT_COLOR)
            self.screen.blit(inactive_text, (HUD_SIDE_MARGIN, badge_y))
            return

        badge_x = HUD_SIDE_MARGIN
        for kind, time_left in self.active_powerups.items():
            text = self.micro_font.render(
                f"{POWERUP_LABELS[kind]} {time_left:0.1f}s",
                True,
                TEXT_COLOR,
            )
            badge_rect = pygame.Rect(badge_x, badge_y, text.get_width() + 26, 34)
            pygame.draw.rect(self.screen, POWERUP_COLORS[kind], badge_rect, border_radius=17)
            self.screen.blit(text, (badge_rect.x + 13, badge_rect.y + 6))
            badge_x += badge_rect.width + 12

    def draw_menu(self) -> None:
        self.draw_fullscreen_overlay()
        title = self.message_font.render("DODGE SQUARES", True, TEXT_COLOR)
        subtitle = self.small_font.render("Arcade survival mode", True, ACCENT_COLOR)
        prompt = self.small_font.render("Press ENTER to start", True, TEXT_COLOR)
        score_line = self.small_font.render(
            f"High Score {self.high_score:05d}",
            True,
            SUBTEXT_COLOR,
        )

        self.screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 180)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WINDOW_WIDTH // 2, 250)))
        self.screen.blit(prompt, prompt.get_rect(center=(WINDOW_WIDTH // 2, 318)))
        self.screen.blit(score_line, score_line.get_rect(center=(WINDOW_WIDTH // 2, 362)))

        card_rect = pygame.Rect(44, 450, WINDOW_WIDTH - 88, 270)
        pygame.draw.rect(self.screen, PANEL_COLOR, card_rect, border_radius=24)
        pygame.draw.rect(self.screen, GRID_COLOR, card_rect, width=2, border_radius=24)

        lines = [
            "Move with Left / Right or A / D",
            "Straight divers open the run",
            "Zigzags sweep sideways, trackers hunt your lane",
            "Shield blocks one crash while the timer holds",
            "Time Warp slows the whole swarm",
            "Survive longer and everything gets meaner",
        ]
        y = card_rect.y + 28
        for line in lines:
            text = self.micro_font.render(line, True, TEXT_COLOR)
            self.screen.blit(text, (card_rect.x + 24, y))
            y += 36

        footer = self.micro_font.render("ESC quits. Mercifully.", True, SUBTEXT_COLOR)
        self.screen.blit(footer, footer.get_rect(center=(WINDOW_WIDTH // 2, 790)))

    def draw_pause_overlay(self) -> None:
        self.draw_fullscreen_overlay()
        paused_text = self.message_font.render("PAUSED", True, TEXT_COLOR)
        prompt_text = self.small_font.render("Press P to resume", True, SUBTEXT_COLOR)
        self.screen.blit(paused_text, paused_text.get_rect(center=(WINDOW_WIDTH // 2, 390)))
        self.screen.blit(prompt_text, prompt_text.get_rect(center=(WINDOW_WIDTH // 2, 460)))

    def draw_game_over(self) -> None:
        self.draw_fullscreen_overlay()
        game_over_text = self.message_font.render("GAME OVER", True, TEXT_COLOR)
        final_score_text = self.score_font.render(
            f"Final {self.final_score:05d}",
            True,
            TEXT_COLOR,
        )
        high_score_text = self.small_font.render(
            f"Best {self.high_score:05d}",
            True,
            ACCENT_COLOR,
        )
        prompt_text = self.small_font.render("Press ENTER to run again", True, SUBTEXT_COLOR)

        center_x = WINDOW_WIDTH // 2
        self.screen.blit(game_over_text, game_over_text.get_rect(center=(center_x, 330)))
        self.screen.blit(final_score_text, final_score_text.get_rect(center=(center_x, 430)))
        self.screen.blit(high_score_text, high_score_text.get_rect(center=(center_x, 486)))
        self.screen.blit(prompt_text, prompt_text.get_rect(center=(center_x, 560)))

    def draw_fullscreen_overlay(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill(OVERLAY_COLOR)
        self.screen.blit(overlay, (0, 0))


def main() -> None:
    DodgeSquaresGame().run()


if __name__ == "__main__":
    main()
