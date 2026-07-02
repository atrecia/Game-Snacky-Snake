from __future__ import annotations

import pygame

from snake_game import SnakeGame


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    game = SnakeGame(screen, clock)
    game.run()


if __name__ == "__main__":
    main()
