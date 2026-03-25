import random
from dataclasses import dataclass

import pygame

from settings import (
    BACKGROUND_COLOR,
    ENEMY_COLOR,
    ENEMY_SIZE_MAX,
    ENEMY_SIZE_MIN,
    ENEMY_SPEED_MAX,
    ENEMY_SPEED_MIN,
    FPS,
    GRID_COLOR,
    HUD_SIDE_MARGIN,
    HUD_TOP_MARGIN,
    OVERLAY_COLOR,
    PLAYER_BOTTOM_MARGIN,
    PLAYER_COLOR,
    PLAYER_HEIGHT,
    PLAYER_SPEED,
    PLAYER_WIDTH,
    SCORE_RATE,
    SPAWN_ACCELERATION,
    SPAWN_INTERVAL_MIN,
    SPAWN_INTERVAL_START,
    SUBTEXT_COLOR,
    TEXT_COLOR,
    WINDOW_HEIGHT,
    WINDOW_TITLE,
    WINDOW_WIDTH,
)


PLAYING = "playing"
GAME_OVER = "game_over"


@dataclass
class Enemy:
    rect: pygame.Rect
    speed: float


class DodgeSquaresGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.score_font = pygame.font.SysFont("arial", 52, bold=True)
        self.message_font = pygame.font.SysFont("arial", 68, bold=True)
        self.small_font = pygame.font.SysFont("arial", 28, bold=True)
        self.reset()

    def reset(self) -> None:
        player_x = (WINDOW_WIDTH - PLAYER_WIDTH) // 2
        player_y = WINDOW_HEIGHT - PLAYER_BOTTOM_MARGIN - PLAYER_HEIGHT
        self.player = pygame.Rect(player_x, player_y, PLAYER_WIDTH, PLAYER_HEIGHT)
        self.enemies: list[Enemy] = []
        self.state = PLAYING
        self.spawn_timer = 0.0
        self.survival_time = 0.0
        self.final_score = 0

    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            running = self.handle_events()
            if self.state == PLAYING:
                self.update(dt)
            self.draw()

        pygame.quit()

    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_r and self.state == GAME_OVER:
                    self.reset()
        return True

    def update(self, dt: float) -> None:
        self.survival_time += dt
        self.move_player(dt)
        self.spawn_enemies(dt)
        self.update_enemies(dt)
        self.check_collisions()

    def move_player(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        direction = 0
        if keys[pygame.K_LEFT]:
            direction -= 1
        if keys[pygame.K_RIGHT]:
            direction += 1

        self.player.x += int(direction * PLAYER_SPEED * dt)
        self.player.x = max(0, min(self.player.x, WINDOW_WIDTH - PLAYER_WIDTH))

    def spawn_enemies(self, dt: float) -> None:
        self.spawn_timer += dt
        spawn_interval = max(
            SPAWN_INTERVAL_MIN,
            SPAWN_INTERVAL_START - self.survival_time * SPAWN_ACCELERATION,
        )

        while self.spawn_timer >= spawn_interval:
            self.spawn_timer -= spawn_interval
            self.enemies.append(self.create_enemy())

    def create_enemy(self) -> Enemy:
        size = random.randint(ENEMY_SIZE_MIN, ENEMY_SIZE_MAX)
        x = random.randint(0, WINDOW_WIDTH - size)
        rect = pygame.Rect(x, -size, size, size)
        speed_boost = min(180, self.survival_time * 9)
        speed = random.uniform(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX) + speed_boost
        return Enemy(rect=rect, speed=speed)

    def update_enemies(self, dt: float) -> None:
        active_enemies: list[Enemy] = []
        for enemy in self.enemies:
            enemy.rect.y += int(enemy.speed * dt)
            if enemy.rect.top <= WINDOW_HEIGHT:
                active_enemies.append(enemy)
        self.enemies = active_enemies

    def check_collisions(self) -> None:
        for enemy in self.enemies:
            if enemy.rect.colliderect(self.player):
                self.final_score = self.current_score
                self.state = GAME_OVER
                break

    @property
    def current_score(self) -> int:
        return int(self.survival_time * SCORE_RATE)

    def draw(self) -> None:
        self.screen.fill(BACKGROUND_COLOR)
        self.draw_background()
        self.draw_enemies()
        pygame.draw.rect(self.screen, PLAYER_COLOR, self.player, border_radius=8)
        self.draw_hud()

        if self.state == GAME_OVER:
            self.draw_game_over()

        pygame.display.flip()

    def draw_background(self) -> None:
        lane_width = WINDOW_WIDTH // 3
        for index in range(1, 3):
            x = lane_width * index
            pygame.draw.line(
                self.screen,
                GRID_COLOR,
                (x, 0),
                (x, WINDOW_HEIGHT),
                width=3,
            )

        for y in range(120, WINDOW_HEIGHT, 160):
            pygame.draw.line(
                self.screen,
                GRID_COLOR,
                (0, y),
                (WINDOW_WIDTH, y),
                width=2,
            )

    def draw_enemies(self) -> None:
        for enemy in self.enemies:
            pygame.draw.rect(self.screen, ENEMY_COLOR, enemy.rect, border_radius=10)

    def draw_hud(self) -> None:
        score_text = self.score_font.render(f"Score {self.current_score}", True, TEXT_COLOR)
        shadow_text = self.score_font.render(f"Score {self.current_score}", True, BACKGROUND_COLOR)
        score_x = HUD_SIDE_MARGIN
        score_y = HUD_TOP_MARGIN
        self.screen.blit(shadow_text, (score_x + 3, score_y + 3))
        self.screen.blit(score_text, (score_x, score_y))

        hint_text = self.small_font.render("ESC quit", True, SUBTEXT_COLOR)
        hint_rect = hint_text.get_rect(topright=(WINDOW_WIDTH - HUD_SIDE_MARGIN, HUD_TOP_MARGIN + 12))
        self.screen.blit(hint_text, hint_rect)

    def draw_game_over(self) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill(OVERLAY_COLOR)
        self.screen.blit(overlay, (0, 0))

        game_over_text = self.message_font.render("GAME OVER", True, TEXT_COLOR)
        final_score_text = self.score_font.render(
            f"Final Score {self.final_score}",
            True,
            TEXT_COLOR,
        )
        restart_text = self.small_font.render("Press R to restart", True, SUBTEXT_COLOR)

        center_x = WINDOW_WIDTH // 2
        center_y = WINDOW_HEIGHT // 2

        game_over_rect = game_over_text.get_rect(center=(center_x, center_y - 60))
        final_score_rect = final_score_text.get_rect(center=(center_x, center_y + 10))
        restart_rect = restart_text.get_rect(center=(center_x, center_y + 78))

        self.screen.blit(game_over_text, game_over_rect)
        self.screen.blit(final_score_text, final_score_rect)
        self.screen.blit(restart_text, restart_rect)


def main() -> None:
    DodgeSquaresGame().run()


if __name__ == "__main__":
    main()
