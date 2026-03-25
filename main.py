import random
from dataclasses import dataclass

import pygame


WIDTH = 540
HEIGHT = 960
FPS = 60

BACKGROUND = (16, 18, 24)
GRID = (28, 32, 44)
PLAYER_COLOR = (255, 210, 70)
ENEMY_COLOR = (255, 84, 84)
TEXT_COLOR = (244, 247, 255)
MUTED_TEXT = (160, 170, 190)
ACCENT = (83, 184, 255)
GAME_OVER_OVERLAY = (8, 10, 16, 210)

PLAYER_WIDTH = 110
PLAYER_HEIGHT = 36
PLAYER_SPEED = 420
PLAYER_Y = HEIGHT - 110

ENEMY_MIN_SIZE = 58
ENEMY_MAX_SIZE = 118
ENEMY_BASE_SPEED = 290
SPAWN_INTERVAL = 0.65


@dataclass
class Enemy:
    rect: pygame.Rect
    speed: float


def draw_background(screen: pygame.Surface) -> None:
    screen.fill(BACKGROUND)

    for y in range(0, HEIGHT, 80):
        pygame.draw.line(screen, GRID, (0, y), (WIDTH, y), 2)

    for x in range(0, WIDTH, 90):
        pygame.draw.line(screen, GRID, (x, 0), (x, HEIGHT), 2)


def draw_player(screen: pygame.Surface, rect: pygame.Rect) -> None:
    shadow_rect = rect.move(0, 8)
    pygame.draw.rect(screen, (0, 0, 0), shadow_rect, border_radius=12)
    pygame.draw.rect(screen, PLAYER_COLOR, rect, border_radius=12)
    pygame.draw.rect(screen, (255, 245, 190), rect, width=4, border_radius=12)


def draw_enemy(screen: pygame.Surface, rect: pygame.Rect) -> None:
    shadow_rect = rect.move(0, 8)
    pygame.draw.rect(screen, (0, 0, 0), shadow_rect, border_radius=10)
    pygame.draw.rect(screen, ENEMY_COLOR, rect, border_radius=10)
    pygame.draw.rect(screen, (255, 195, 195), rect, width=4, border_radius=10)


def draw_hud(
    screen: pygame.Surface,
    score: int,
    hud_font: pygame.font.Font,
    small_font: pygame.font.Font,
) -> None:
    label = small_font.render("SCORE", True, MUTED_TEXT)
    value = hud_font.render(str(score), True, TEXT_COLOR)

    screen.blit(label, (28, 22))
    screen.blit(value, (26, 48))

    hint = small_font.render("Move: LEFT / RIGHT   Quit: ESC", True, MUTED_TEXT)
    hint_rect = hint.get_rect(midtop=(WIDTH // 2, 22))
    screen.blit(hint, hint_rect)


def draw_game_over(
    screen: pygame.Surface,
    score: int,
    title_font: pygame.font.Font,
    hud_font: pygame.font.Font,
    small_font: pygame.font.Font,
) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill(GAME_OVER_OVERLAY)
    screen.blit(overlay, (0, 0))

    title = title_font.render("GAME OVER", True, TEXT_COLOR)
    score_label = small_font.render("FINAL SCORE", True, MUTED_TEXT)
    score_value = hud_font.render(str(score), True, ACCENT)
    restart = small_font.render("Press R to restart", True, TEXT_COLOR)
    quit_hint = small_font.render("Press ESC to quit", True, MUTED_TEXT)

    center_x = WIDTH // 2
    screen.blit(title, title.get_rect(center=(center_x, HEIGHT // 2 - 90)))
    screen.blit(score_label, score_label.get_rect(center=(center_x, HEIGHT // 2 - 12)))
    screen.blit(score_value, score_value.get_rect(center=(center_x, HEIGHT // 2 + 44)))
    screen.blit(restart, restart.get_rect(center=(center_x, HEIGHT // 2 + 124)))
    screen.blit(quit_hint, quit_hint.get_rect(center=(center_x, HEIGHT // 2 + 164)))


def spawn_enemy(elapsed_time: float) -> Enemy:
    size = random.randint(ENEMY_MIN_SIZE, ENEMY_MAX_SIZE)
    x = random.randint(24, WIDTH - size - 24)
    speed = ENEMY_BASE_SPEED + elapsed_time * 18 + random.randint(0, 120)
    rect = pygame.Rect(x, -size, size, size)
    return Enemy(rect=rect, speed=speed)


def reset_game() -> tuple[pygame.Rect, list[Enemy], float, float, int, bool]:
    player = pygame.Rect(
        (WIDTH - PLAYER_WIDTH) // 2,
        PLAYER_Y,
        PLAYER_WIDTH,
        PLAYER_HEIGHT,
    )
    enemies: list[Enemy] = []
    elapsed_time = 0.0
    spawn_timer = 0.0
    score = 0
    game_over = False
    return player, enemies, elapsed_time, spawn_timer, score, game_over


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Dodge Squares")

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    title_font = pygame.font.SysFont("arial", 64, bold=True)
    hud_font = pygame.font.SysFont("arial", 72, bold=True)
    small_font = pygame.font.SysFont("arial", 28, bold=True)

    player, enemies, elapsed_time, spawn_timer, score, game_over = reset_game()
    running = True

    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game_over:
                    player, enemies, elapsed_time, spawn_timer, score, game_over = reset_game()

        keys = pygame.key.get_pressed()

        if not game_over:
            direction = 0
            if keys[pygame.K_LEFT]:
                direction -= 1
            if keys[pygame.K_RIGHT]:
                direction += 1

            player.x += int(direction * PLAYER_SPEED * dt)
            player.x = max(24, min(WIDTH - player.width - 24, player.x))

            elapsed_time += dt
            score = int(elapsed_time * 10)

            spawn_timer += dt
            difficulty_scale = max(0.28, SPAWN_INTERVAL - elapsed_time * 0.01)
            if spawn_timer >= difficulty_scale:
                enemies.append(spawn_enemy(elapsed_time))
                spawn_timer = 0.0

            for enemy in enemies:
                enemy.rect.y += int(enemy.speed * dt)

            enemies = [enemy for enemy in enemies if enemy.rect.top <= HEIGHT + 40]

            if any(enemy.rect.colliderect(player) for enemy in enemies):
                game_over = True

        draw_background(screen)
        draw_hud(screen, score, hud_font, small_font)
        draw_player(screen, player)

        for enemy in enemies:
            draw_enemy(screen, enemy.rect)

        if game_over:
            draw_game_over(screen, score, title_font, hud_font, small_font)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
