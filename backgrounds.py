from __future__ import annotations

import random
from typing import Tuple

import pygame


def build_play_background(size: Tuple[int, int]) -> pygame.Surface:
    width, height = size
    surface = pygame.Surface((width, height))

    gradient = [
        (0.0, (10, 5, 25)),    # Deep space purple
        (0.4, (15, 10, 40)),   # Mid-tone blue/purple
        (0.75, (30, 20, 60)),  # Lighter nebula region
        (1.0, (5, 3, 15)),     # Darkest space
    ]

    def blend(a: Tuple[int, int, int], b: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
        return (
            int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t),
        )

    for y in range(height):
        pos = y / max(1, height - 1)
        for idx in range(len(gradient) - 1):
            start_pos, start_col = gradient[idx]
            end_pos, end_col = gradient[idx + 1]
            if start_pos <= pos <= end_pos:
                local_t = 0 if end_pos == start_pos else (pos - start_pos) / (end_pos - start_pos)
                color = blend(start_col, end_col, local_t)
                break
        else:
            color = gradient[-1][1]
        pygame.draw.line(surface, color, (0, y), (width, y))

    rng = random.Random(1770)

    stars = pygame.Surface((width, height), pygame.SRCALPHA)
    star_colors = [(255, 255, 255), (200, 220, 255), (255, 230, 200), (180, 210, 255)]
    star_count = int(width * height * 0.002) # More stars
    for _ in range(star_count):
        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)
        radius = rng.choice([1, 1, 1, 1, 2, 2, 3])
        alpha = rng.randint(100, 240)
        color = star_colors[rng.randrange(len(star_colors))]
        pygame.draw.circle(stars, (*color, alpha), (x, y), radius)
        if radius > 1 and rng.random() < 0.2: # More prominent star flares
            pygame.draw.line(stars, (*color, alpha), (x - radius * 2, y), (x + radius * 2, y), 1)
            pygame.draw.line(stars, (*color, alpha), (x, y - radius * 2), (x, y + radius * 2), 1)
    surface.blit(stars, (0, 0))

    haze = pygame.Surface((width, height), pygame.SRCALPHA)
    for y in range(height):
        depth = y / max(1, height - 1) # More subtle haze
        alpha = int(60 * max(0.0, 1 - abs(depth - 0.5) * 2.0))
        color = (40, 50, 80, alpha)
        pygame.draw.line(haze, color, (0, y), (width, y))
    surface.blit(haze, (0, 0))

    return surface
