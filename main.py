import random
import sys
from dataclasses import dataclass

import pygame


WIDTH = 540
HEIGHT = 960
FPS = 60

BG_TOP = (18, 22, 35)
BG_BOTTOM = (8, 11, 18)
GRID = (40, 47, 70)
PLAYER_COLOR = (80, 245, 255)
PLAYER_GLOW = (140, 255, 255)
ENEMY_COLOR = (255, 98, 66)
ENEMY_GLOW = (255, 155, 120)
TEXT_COLOR = (244, 247, 255)
MUTED_TEXT = (157, 168, 193)
GAME_OVER_PANEL = (12, 15, 25)

PLAYER_WIDTH = 140
PLAYER_HEIGHT = 28
PLAYER_SPEED = 540
PLAYER_Y = HEIGHT - 120

ENEMY_MIN_SIZE = 68
ENEMY_MAX_SIZE = 108
INITIAL_SPAWN_INTERVAL = 0.82
MIN_SPAWN_INTERVAL = 0.28
INITIAL_ENEMY_SPEED = 280
MAX_ENEMY_SPEED = 680


@dataclass
class Enemy:
    rect: pygame.Rect
    y: float
    speed: float


class DodgeSquaresGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Dodge Squares")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.score_font = pygame.font.Font(None, 78)
        self.ui_font = pygame.font.Font(None, 40)
        self.title_font = pygame.font.Font(None, 96)
        self.running = True
        self.reset()

    def reset(self) -> None:
        self.player = pygame.Rect(
            (WIDTH - PLAYER_WIDTH) // 2,
            PLAYER_Y,
            PLAYER_WIDTH,
            PLAYER_HEIGHT,
        )
        self.enemies: list[Enemy] = []
        self.spawn_timer = 0.0
        self.elapsed_time = 0.0
        self.score = 0
        self.game_over = False

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            self.handle_events()
            if not self.game_over:
                self.update(dt)
            self.draw()
        pygame.quit()
        sys.exit()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r and self.game_over:
                    self.reset()

    def update(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        move_direction = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
        self.player.x += int(move_direction * PLAYER_SPEED * dt)
        self.player.x = max(24, min(WIDTH - self.player.width - 24, self.player.x))

        self.elapsed_time += dt
        self.score = int(self.elapsed_time * 10)

        difficulty = min(self.elapsed_time / 35, 1.0)
        spawn_interval = INITIAL_SPAWN_INTERVAL - (
            INITIAL_SPAWN_INTERVAL - MIN_SPAWN_INTERVAL
        ) * difficulty
        fall_speed = INITIAL_ENEMY_SPEED + (MAX_ENEMY_SPEED - INITIAL_ENEMY_SPEED) * difficulty

        self.spawn_timer += dt
        while self.spawn_timer >= spawn_interval:
            self.spawn_timer -= spawn_interval
            self.spawn_enemy(fall_speed)

        for enemy in self.enemies:
            enemy.y += enemy.speed * dt
            enemy.rect.y = int(enemy.y)

        self.enemies = [enemy for enemy in self.enemies if enemy.rect.top <= HEIGHT + 140]

        if any(enemy.rect.colliderect(self.player) for enemy in self.enemies):
            self.game_over = True

    def spawn_enemy(self, base_speed: float) -> None:
        size = random.randint(ENEMY_MIN_SIZE, ENEMY_MAX_SIZE)
        margin = 24
        x = random.randint(margin, WIDTH - size - margin)
        speed = base_speed * random.uniform(0.92, 1.16)
        self.enemies.append(Enemy(pygame.Rect(x, -size, size, size), float(-size), speed))

    def draw(self) -> None:
        self.draw_background()
        self.draw_enemies()
        self.draw_player()
        self.draw_hud()

        if self.game_over:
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

        for y in range(90, HEIGHT, 120):
            pygame.draw.line(self.screen, GRID, (28, y), (WIDTH - 28, y), 2)

    def draw_player(self) -> None:
        glow_rect = self.player.inflate(18, 18)
        pygame.draw.rect(self.screen, PLAYER_GLOW, glow_rect, border_radius=20)
        pygame.draw.rect(self.screen, PLAYER_COLOR, self.player, border_radius=14)

    def draw_enemies(self) -> None:
        for enemy in self.enemies:
            rect = enemy.rect
            glow_rect = rect.inflate(14, 14)
            pygame.draw.rect(self.screen, ENEMY_GLOW, glow_rect, border_radius=18)
            pygame.draw.rect(self.screen, ENEMY_COLOR, rect, border_radius=14)

    def draw_hud(self) -> None:
        score_label = self.score_font.render(f"{self.score:04}", True, TEXT_COLOR)
        score_rect = score_label.get_rect(center=(WIDTH // 2, 72))
        self.screen.blit(score_label, score_rect)

        subtitle = self.ui_font.render("SURVIVE", True, MUTED_TEXT)
        subtitle_rect = subtitle.get_rect(center=(WIDTH // 2, 116))
        self.screen.blit(subtitle, subtitle_rect)

        controls = self.ui_font.render("ARROWS TO MOVE   ESC TO QUIT", True, MUTED_TEXT)
        self.screen.blit(controls, (34, HEIGHT - 52))

    def draw_game_over(self) -> None:
        panel = pygame.Rect(44, HEIGHT // 2 - 170, WIDTH - 88, 280)
        pygame.draw.rect(self.screen, GAME_OVER_PANEL, panel, border_radius=28)
        pygame.draw.rect(self.screen, ENEMY_COLOR, panel, width=4, border_radius=28)

        title = self.title_font.render("GAME OVER", True, TEXT_COLOR)
        title_rect = title.get_rect(center=(WIDTH // 2, panel.top + 72))
        self.screen.blit(title, title_rect)

        score_text = self.ui_font.render(f"FINAL SCORE  {self.score:04}", True, TEXT_COLOR)
        score_rect = score_text.get_rect(center=(WIDTH // 2, panel.top + 144))
        self.screen.blit(score_text, score_rect)

        restart_text = self.ui_font.render("PRESS R TO RESTART", True, MUTED_TEXT)
        restart_rect = restart_text.get_rect(center=(WIDTH // 2, panel.top + 204))
        self.screen.blit(restart_text, restart_rect)


if __name__ == "__main__":
    DodgeSquaresGame().run()
