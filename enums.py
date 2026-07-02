from __future__ import annotations

from enum import Enum
from typing import Dict, Tuple


class Direction(Enum):
    RIGHT = (1, 0)
    LEFT = (-1, 0)
    DOWN = (0, 1)
    UP = (0, -1)

    @property
    def vector(self) -> Tuple[int, int]:
        return self.value


OPPOSITE: Dict["Direction", "Direction"] = {
    Direction.RIGHT: Direction.LEFT,
    Direction.LEFT: Direction.RIGHT,
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
}


class GameState(Enum):
    MENU = "menu"
    SETTINGS = "settings"
    PLAYING = "playing"
    PAUSED = "paused"
