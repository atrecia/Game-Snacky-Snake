from __future__ import annotations

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
GRID_SIZE = 25
FRAMERATE = 60
MOVE_SPEED = GRID_SIZE / 5
HEAD_HIGHLIGHT = (255, 234, 226)
FRUIT_COLOR = (255, 100, 220)  # Galaxy Pink/Magenta
BACKGROUND = (20, 20, 28)
GRID_COLOR = (35, 35, 45)
TEXT_COLOR = (250, 240, 230)
SPLASH_COLOR = (248, 248, 240)
MENU_PANEL = (20, 18, 38)  # Deep Purple/Blue
MENU_PANEL_BORDER = (110, 90, 220)  # Lighter Purple
MENU_SHADOW = (5, 3, 12)
SNAKE_BODY = (90, 200, 150)
SNAKE_BODY_SHADOW = (24, 50, 40)
SNAKE_ACCENT = (170, 250, 210)
SNAKE_EYE = (16, 28, 24)
FIELD_BORDER = (60, 64, 86)
FIELD_SURFACE = (28, 30, 43)
FIELD_SURFACE_LIGHT = (40, 44, 60)
HUD_PANEL = (16, 18, 28)
HUD_BORDER = (70, 76, 102)
BONUS_PRIMARY = (255, 196, 120)
BONUS_RING = (255, 230, 180)

BONUS_TYPES = [
    {"name": "Mega Dose", "value": 3, "growth": 2, "color": (255, 188, 110)},
    {"name": "Turbo Shot", "value": 2, "growth": 3, "color": (140, 210, 255)},
    {"name": "Gold Pill", "value": 4, "growth": 1, "color": (255, 220, 130)},
]

LEVELS = [
    ("Easy", 0.7),
    ("Medium", 1.0),
    ("Hard", 1.4),
]

SPEED_MODES = [
    ("Normal", 0.9),
    ("Turbo", 1.3),
]

SNAKE_SKINS = [
    {
        "name": "Ular Hijau",
        "style": "classic",
        "palette": {
            "body": (76, 180, 120),
            "accent": (150, 230, 190),
            "iris": (248, 232, 168),
            "tongue": (255, 100, 130),
            "shadow": (28, 70, 46),
            "spine": (220, 255, 220),
        },
        "shape": {
            "body_scale": 0.7,
            "accent_scale": 0.45,
            "highlight_scale": 0.2,
            "head_scale": 1.0,
            "segment_scale": 0.38,
            "tail_scale": 0.85,
            "tongue_scale": 1.0,
        },
    },
    {
        "name": "Ular Ungu",
        "style": "classic",
        "palette": {
            "body": (132, 118, 220),
            "accent": (210, 160, 255),
            "iris": (255, 220, 250),
            "tongue": (255, 120, 200),
            "shadow": (40, 30, 80),
            "spine": (255, 240, 255),
        },
        "shape": {
            "body_scale": 0.8,
            "accent_scale": 0.35,
            "highlight_scale": 0.18,
            "head_scale": 1.15,
            "segment_scale": 0.32,
            "tail_scale": 0.75,
            "tongue_scale": 1.25,
        },
    },
    {
        "name": "Ular Biru",
        "style": "classic",
        "palette": {
            "body": (72, 140, 220),
            "accent": (130, 200, 255),
            "iris": (220, 240, 255),
            "tongue": (255, 110, 160),
            "shadow": (20, 44, 80),
            "spine": (210, 235, 255),
        },
        "shape": {
            "body_scale": 0.9,
            "accent_scale": 0.5,
            "highlight_scale": 0.22,
            "head_scale": 1.2,
            "segment_scale": 0.42,
            "tail_scale": 0.9,
            "tongue_scale": 0.85,
        },
    },
    {
        "name": "Ular Pink",
        "style": "classic",
        "palette": {
            "body": (255, 110, 180),
            "accent": (255, 182, 193),
            "iris": (173, 216, 230),
            "tongue": (220, 20, 60),
            "shadow": (100, 40, 90),
            "spine": (255, 240, 245),
        },
        "shape": {
            "body_scale": 0.8,
            "accent_scale": 0.4,
            "highlight_scale": 0.2,
            "head_scale": 1.1,
            "segment_scale": 0.35,
            "tail_scale": 0.8,
            "tongue_scale": 1.1,
        },
    },
]
