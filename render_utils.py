from __future__ import annotations

from typing import Tuple
import pygame

from config import (
    FRUIT_COLOR,
    GRID_SIZE,
    SNAKE_ACCENT,
    SNAKE_BODY,
    SNAKE_BODY_SHADOW,
    SNAKE_EYE,
)
from enums import Direction


def draw_menu_art(surface: pygame.Surface, area: pygame.Rect) -> None:
    if area.width <= 0 or area.height <= 0:
        return

    base_surface = pygame.Surface((420, 260), pygame.SRCALPHA)
    base_rect = base_surface.get_rect()
    pygame.draw.rect(base_surface, (18, 22, 30, 140), base_rect, border_radius=40)

    for stripe in range(6):
        alpha = 18 * stripe + 20
        color = (30 + stripe * 4, 36 + stripe * 5, 46 + stripe * 6, alpha)
        pygame.draw.circle(
            base_surface,
            color,
            (120, 200),
            200 - stripe * 20,
            2,
        )

    body_points = [
        (40, 190),
        (90, 140),
        (150, 120),
        (220, 140),
        (280, 90),
        (340, 80),
        (380, 120),
    ]

    shadow_points = [(x + 12, y + 18) for x, y in body_points]
    pygame.draw.lines(base_surface, SNAKE_BODY_SHADOW, False, shadow_points, 40)
    pygame.draw.lines(base_surface, SNAKE_BODY, False, body_points, 32)

    for idx, (px, py) in enumerate(body_points[:-1]):
        if idx % 2 == 0:
            pygame.draw.circle(base_surface, SNAKE_ACCENT, (int(px), int(py)), 8, 0)

    head_center = body_points[-1]
    pygame.draw.circle(base_surface, SNAKE_BODY_SHADOW, (head_center[0] + 10, head_center[1] + 12), 30)
    pygame.draw.circle(base_surface, SNAKE_ACCENT, head_center, 30)
    pygame.draw.circle(base_surface, SNAKE_BODY, head_center, 26)

    eye_center = (head_center[0] + 10, head_center[1] - 6)
    pygame.draw.circle(base_surface, SNAKE_EYE, eye_center, 5)
    pygame.draw.circle(base_surface, (245, 255, 255), (eye_center[0] - 2, eye_center[1] - 2), 2)
    tongue_points = [
        (head_center[0] + 26, head_center[1]),
        (head_center[0] + 46, head_center[1] - 6),
        (head_center[0] + 44, head_center[1] + 6),
    ]
    pygame.draw.polygon(base_surface, FRUIT_COLOR, tongue_points)

    apple_center = (body_points[0][0] - 10, body_points[0][1] + 20)
    pygame.draw.circle(base_surface, FRUIT_COLOR, apple_center, 18)
    pygame.draw.rect(
        base_surface,
        (70, 140, 90),
        pygame.Rect(apple_center[0] - 2, apple_center[1] - 28, 4, 14),
    )
    pygame.draw.circle(base_surface, (90, 180, 120), (apple_center[0] + 10, apple_center[1] - 22), 8)

    spark_positions = [
        (260, 50),
        (320, 40),
        (370, 60),
    ]
    for sp_x, sp_y in spark_positions:
        pygame.draw.circle(base_surface, (255, 255, 255, 160), (sp_x, sp_y), 3)
        pygame.draw.circle(base_surface, FRUIT_COLOR, (sp_x + 12, sp_y + 6), 3)

    art_width, art_height = base_surface.get_size()
    scale = min(area.width / art_width, area.height / art_height)
    scale = max(scale, 0.1)
    scaled_surface = pygame.transform.smoothscale(
        base_surface, (max(40, int(art_width * scale)), max(40, int(art_height * scale)))
    )
    scaled_rect = scaled_surface.get_rect(center=area.center)
    surface.blit(scaled_surface, scaled_rect)
