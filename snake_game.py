   
from __future__ import annotations

import math
import os
import random
import wave
from array import array
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

from audio import AudioManager
from backgrounds import build_play_background
from config import (
    BACKGROUND,    
    BONUS_PRIMARY,
    BONUS_RING,
    BONUS_TYPES,
    FIELD_BORDER,
    FIELD_SURFACE,
    FIELD_SURFACE_LIGHT,
    FRAMERATE,
    FRUIT_COLOR,
    GRID_SIZE,
    HEAD_HIGHLIGHT,
    HUD_BORDER,
    HUD_PANEL,
    LEVELS,
    MENU_PANEL,
    MENU_PANEL_BORDER,
    MENU_SHADOW,
    MOVE_SPEED,
    SNAKE_ACCENT,
    SNAKE_BODY,
    SNAKE_BODY_SHADOW,
    SNAKE_EYE,
    SNAKE_SKINS,
    SPEED_MODES,
    SPLASH_COLOR,
    TEXT_COLOR,
)
from enums import Direction, GameState, OPPOSITE
from render_utils import draw_menu_art


SNAKE_EYE = (18, 18, 24)

SNAKE_SKINS = [
    {"name": "Red", "style": "classic", "palette": {"body": (220, 50, 50), "accent": (255, 120, 120)}},
    {"name": "Yelow", "style": "classic", "palette": {"body": (230, 210, 40), "accent": (255, 240, 120)}},
    {"name": "Green", "style": "classic", "palette": {"body": (50, 200, 90), "accent": (120, 240, 150)}},
    {"name": "Blue", "style": "classic", "palette": {"body": (60, 130, 255), "accent": (130, 180, 255)}},
    {"name": "Purple", "style": "classic", "palette": {"body": (160, 70, 240), "accent": (200, 140, 255)}},
    {"name": "Pink", "style": "classic", "palette": {"body": (255, 105, 180), "accent": (255, 182, 210)}},
    {"name": "Oranye", "style": "classic", "palette": {"body": (255, 165, 0), "accent": (255, 200, 100)}},
    {
        "name": "Rainbow",
        "style": "classic",
        "palette": {
            "body": (255, 80, 80),
            "accent": (255, 255, 80),
            "spine": (80, 255, 80),
            "highlight": (80, 255, 255),
            "iris": (80, 80, 255),
            "pupil": (255, 80, 255),
        },
        "shape": {
            "body_scale": 0.8,
            "accent_scale": 0.65,
            "highlight_scale": 0.45,
            "head_scale": 1.05,
            "segment_scale": 0.4,
            "tail_scale": 0.9,
            "tongue_scale": 1.1,
        },
    },
]


def _shift_color(color: Tuple[int, int, int], delta: int) -> Tuple[int, int, int]:
    return tuple(max(0, min(255, component + delta)) for component in color)


@dataclass
class SnakeGame:
    screen: pygame.Surface
    clock: pygame.time.Clock

    def __post_init__(self) -> None:
        pygame.display.set_caption("Snake Game")
        self.font = pygame.font.SysFont("futura", 26)
        self.title_font = pygame.font.SysFont("futura", 54, bold=True)
        self.menu_font = pygame.font.SysFont("futura", 32)
        self.score_font = pygame.font.SysFont("futura", 20, bold=True)
        self.small_font = pygame.font.SysFont("futura", 20)
        self.alert_font = pygame.font.SysFont("futura", 44, bold=True)
        self.prompt_font = pygame.font.SysFont("futura", 22)
        self.viewport_width = self.screen.get_width()
        self.viewport_height = self.screen.get_height()
        self.board_width = max(
            GRID_SIZE, ((self.viewport_width + GRID_SIZE - 1) // GRID_SIZE) * GRID_SIZE
        )
        self.board_height = max(
            GRID_SIZE, ((self.viewport_height + GRID_SIZE - 1) // GRID_SIZE) * GRID_SIZE
        )
        self.board_offset_x = (self.viewport_width - self.board_width) // 2
        self.board_offset_y = (self.viewport_height - self.board_height) // 2
        self.board_rect = pygame.Rect(
            self.board_offset_x, self.board_offset_y, self.board_width, self.board_height
        )
        self.assets_dir = os.path.join(os.path.dirname(__file__), "assets")
        self._ensure_assets_dir()
        self.play_background = self._build_play_background()
        self.menu_background = build_play_background((self.viewport_width, self.viewport_height))
        self.audio_manager = AudioManager(self.assets_dir)
        self.try_again_timer = 0
        self.state = GameState.MENU
        self.awaiting_restart = False        
        self._init_music()
        self.exit_confirmation_active = False
        self.exit_confirm_selection = 1
        self.level_index = 1
        self.speed_mode_index = 0        
        self.skin_index = 0
        self.settings_selection = 0
        self.menu_page_index = 0
        self.menu_page_count = 1
        self.splashes: List[dict] = []
        self.reset()

    def reset(self) -> None:
        cols = max(3, self.board_width // GRID_SIZE)
        rows = max(3, self.board_height // GRID_SIZE)
        center_x = (cols // 2) * GRID_SIZE
        center_y = (rows // 2) * GRID_SIZE
        self.snake = [
            (center_x % self.board_width, center_y % self.board_height),
            ((center_x - GRID_SIZE) % self.board_width, center_y % self.board_height),
            ((center_x - 2 * GRID_SIZE) % self.board_width, center_y % self.board_height),
        ]
        self.direction = Direction.RIGHT
        self.next_direction = self.direction
        self.pending_growth = 0
        self.score = 0
        self.bonus: dict | None = None
        self.bonus_progress = 0
        self.bonus_spawn_goal = random.randint(3, 6)
        self.active_bonus_message = ""
        self.active_bonus_timer = 0
        self.food = self.spawn_food()
        self.move_progress = 0.0
        self.obstacles: List[Tuple[int, int]] = []
        if self.current_level()[0] == "Hard":
            self._update_obstacles()

    def start_game(self) -> None:
        self._cancel_exit_confirmation()
        self.reset()
        self.state = GameState.PLAYING
        self.try_again_timer = 0
        self.awaiting_restart = False
        self.audio_manager.apply_music_for_state(self.state)

    def enter_settings(self) -> None:
        self._cancel_exit_confirmation()
        self.settings_selection = 0
        self.state = GameState.SETTINGS
        self.awaiting_restart = False
        self.try_again_timer = 0
        self.audio_manager.apply_music_for_state(self.state)

    def return_to_menu(self) -> None:
        self._cancel_exit_confirmation()
        self.state = GameState.MENU
        self.awaiting_restart = False
        self.try_again_timer = 0
        self.audio_manager.apply_music_for_state(self.state)
        self.menu_page_index = 0

    def pause_game(self) -> None:
        if self.state == GameState.PLAYING:
            self.state = GameState.PAUSED
            self.audio_manager.apply_music_for_state(self.state)

    def resume_game(self) -> None:
        if self.state == GameState.PAUSED:
            self.state = GameState.PLAYING
            if self.awaiting_restart:
                self.try_again_timer = 0
            self.awaiting_restart = False
            self.audio_manager.apply_music_for_state(self.state)

    def current_level(self) -> Tuple[str, float]:
        return LEVELS[self.level_index]

    def current_speed_mode(self) -> Tuple[str, float]:
        return SPEED_MODES[self.speed_mode_index]

    def current_skin(self) -> dict:
        if not SNAKE_SKINS:
            return {"name": "Default", "style": "classic"}
        return SNAKE_SKINS[self.skin_index % len(SNAKE_SKINS)]

    def spawn_food(self) -> Tuple[int, int]:
        grid_w = self.board_width // GRID_SIZE
        grid_h = self.board_height // GRID_SIZE
        occupied = set(self.snake)
        if self.bonus:
            occupied.add(self.bonus["pos"])
        valid_cells = [
            (x * GRID_SIZE, y * GRID_SIZE)
            for x in range(grid_w)
            for y in range(grid_h)
            if (x * GRID_SIZE, y * GRID_SIZE) not in occupied
        ]
        restricted = self._restricted_food_regions()
        if restricted:
            filtered_cells: List[Tuple[int, int]] = []
            for cell in valid_cells:
                cell_rect = pygame.Rect(
                    self.board_offset_x + cell[0],
                    self.board_offset_y + cell[1],
                    GRID_SIZE,
                    GRID_SIZE,
                )
                if any(cell_rect.colliderect(blocked) for blocked in restricted):
                    continue
                filtered_cells.append(cell)
            if filtered_cells:
                valid_cells = filtered_cells
        if not valid_cells:
            return (0, 0)
        return random.choice(valid_cells)

    def _restricted_food_regions(self) -> List[pygame.Rect]:
        regions: List[pygame.Rect] = []
        score_rect = self._score_panel_rect().inflate(32, 32)
        overlap = score_rect.clip(self.board_rect)
        if overlap.width > 0 and overlap.height > 0:
            regions.append(overlap)
        notch_rect = self._mac_notch_rect().inflate(20, 20)
        notch_overlap = notch_rect.clip(self.board_rect)
        if notch_overlap.width > 0 and notch_overlap.height > 0:
            regions.append(notch_overlap)
        return regions

    def spawn_bonus(self) -> None:
        occupied = set(self.snake)
        occupied.add(self.food)
        grid_w = self.board_width // GRID_SIZE
        grid_h = self.board_height // GRID_SIZE
        valid_cells = [
            (x * GRID_SIZE, y * GRID_SIZE)
            for x in range(grid_w)
            for y in range(grid_h)
            if (x * GRID_SIZE, y * GRID_SIZE) not in occupied
        ]
        if not valid_cells:
            return
        bonus_type = random.choice(BONUS_TYPES)
        lifetime = int(FRAMERATE * random.uniform(4.5, 7.0))
        self.bonus = {
            "pos": random.choice(valid_cells),
            "life": lifetime,
            "max_life": lifetime,
            "value": bonus_type["value"],
            "growth": bonus_type["growth"],
            "name": bonus_type["name"],
            "color": bonus_type["color"],
        }
        self.bonus_progress = 0
        self.bonus_spawn_goal = random.randint(3, 6)

    def turn(self, new_direction: Direction) -> None:
        if new_direction == OPPOSITE[self.direction]:
            return
        self.next_direction = new_direction

    def update(self) -> None:
        level_multiplier = self.current_level()[1]
        mode_multiplier = self.current_speed_mode()[1]
        current_speed = MOVE_SPEED * level_multiplier * mode_multiplier
        self.move_progress += current_speed
        while self.move_progress >= GRID_SIZE:
            self.move_progress -= GRID_SIZE
            if not self.advance_cell():
                break
        self.update_bonus()
        self.update_splashes()
        if self.try_again_timer > 0:
            self.try_again_timer -= 1

    def advance_cell(self) -> bool:
        self.direction = self.next_direction
        dx, dy = self.direction.vector
        head_x, head_y = self.snake[0]
        new_head_x = head_x + dx * GRID_SIZE
        new_head_y = head_y + dy * GRID_SIZE

        is_easy_level = self.current_level()[0] == "Easy"

        if not (0 <= new_head_x < self.board_width and 0 <= new_head_y < self.board_height):
            if is_easy_level:
                new_head_x %= self.board_width
                new_head_y %= self.board_height
                self.audio_manager.play_sound("wall_through")
            else:
                splash_pos = (
                    max(0, min(new_head_x, self.board_width - GRID_SIZE)),
                    max(0, min(new_head_y, self.board_height - GRID_SIZE))
                )
                self.spawn_splash(splash_pos, self.direction)
                self.audio_manager.play_sound("death")
                self.trigger_try_again()
                self.state = GameState.PAUSED
                return False

        new_head = (new_head_x, new_head_y)

        is_hard_level = self.current_level()[0] == "Hard"
        if is_hard_level and new_head in self.obstacles:
            self.spawn_splash(new_head, self.direction)
            self.audio_manager.play_sound("death")
            self.trigger_try_again()
            self.state = GameState.PAUSED
            return False
        if new_head in self.snake:
            self.spawn_splash(new_head, self.direction)
            self.audio_manager.play_sound("death")
            self.trigger_try_again()
            self.state = GameState.PAUSED
            return False

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            self.pending_growth += 1
            self.food = self.spawn_food()
            self.bonus_progress += 1
            if not self.bonus and self.bonus_progress >= self.bonus_spawn_goal:
                self.spawn_bonus()
            if self.current_level()[0] == "Hard":
                self._update_obstacles()
            self.audio_manager.play_sound("fruit")
            self.audio_manager.play_sound("score")
        elif self.bonus and new_head == self.bonus["pos"]:
            bonus = self.bonus
            self.score += bonus["value"]
            self.pending_growth += bonus.get("growth", 2)
            self.active_bonus_message = f"+{bonus['value']} {bonus['name']}"
            self.active_bonus_timer = int(FRAMERATE * 2.5)
            self.bonus = None
            self.bonus_progress = 0
            self.bonus_spawn_goal = random.randint(3, 6)
            self.audio_manager.play_sound("score")
        elif self.pending_growth:
            self.pending_growth -= 1
        else:
            self.snake.pop()
        return True

    def trigger_try_again(self) -> None:
        self.try_again_timer = int(FRAMERATE * 3)
        self.reset()
        self.awaiting_restart = True
        self.audio_manager.apply_music_for_state(self.state)

    def _update_obstacles(self) -> None:
        self.obstacles.clear()
        num_obstacles = 4 + self.score // 2
        occupied = set(self.snake)
        occupied.add(self.food)
        if self.bonus:
            occupied.add(self.bonus["pos"])

        grid_w = self.board_width // GRID_SIZE
        grid_h = self.board_height // GRID_SIZE

        valid_cells = [
            (x * GRID_SIZE, y * GRID_SIZE)
            for x in range(grid_w)
            for y in range(grid_h)
            if (x * GRID_SIZE, y * GRID_SIZE) not in occupied
        ]
        random.shuffle(valid_cells)
 
        # Ensure snake head has some space
        head = self.snake[0]
        valid_cells = [c for c in valid_cells if abs(c[0] - head[0]) > GRID_SIZE * 2 or abs(c[1] - head[1]) > GRID_SIZE * 2]
 
        for _ in range(min(num_obstacles, len(valid_cells))):
            self.obstacles.append(valid_cells.pop())

            if valid_cells:
                self.obstacles.append(valid_cells.pop())

    def draw_field_surface(self) -> None:
        shadow_rect = self.board_rect.inflate(80, 80)
        shadow_surface = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_surface,
            (0, 0, 0, 150),
            shadow_surface.get_rect(),
            border_radius=60,
        )
        self.screen.blit(shadow_surface, (shadow_rect.x - 40, shadow_rect.y + 30))

        border_rect = self.board_rect.inflate(20, 20)
        pygame.draw.rect(self.screen, FIELD_BORDER, border_rect, border_radius=32)
        inner_rect = self.board_rect.inflate(-4, -4)
        pygame.draw.rect(self.screen, FIELD_SURFACE, inner_rect, border_radius=26)
        highlight_rect = inner_rect.inflate(-12, -12)
        pygame.draw.rect(self.screen, FIELD_SURFACE_LIGHT, highlight_rect, width=2, border_radius=22)

        # Draw deadly border effect
        ticks = pygame.time.get_ticks()
        rng = random.Random()

        # 1. Base glowing aura
        pulse = (math.sin(ticks * 0.005) + 1) / 2
        aura_alpha = 80 + pulse * 60
        aura_color = (255, 80, 120, aura_alpha)
        aura_width = 8 + pulse * 5
        aura_rect = self.board_rect.inflate(aura_width, aura_width)
        pygame.draw.rect(self.screen, aura_color, aura_rect, width=int(aura_width / 2), border_radius=30)

        # 2. Solid inner line to define the edge
        inner_line_color = (255, 150, 180)
        inner_line_rect = self.board_rect.inflate(2, 2)
        pygame.draw.rect(self.screen, inner_line_color, inner_line_rect, width=2, border_radius=26)

        # 3. Electric zaps effect
        for i in range(40):  # Number of potential zaps
            rng.seed((ticks // 80) + i * 101) # Seed changes over time but is consistent for each zap
            if rng.random() > 0.4:
                continue

            perimeter = 2 * (self.board_rect.width + self.board_rect.height)
            pos_on_perimeter = rng.random() * perimeter
            
            point = self._get_point_on_rect_perimeter(self.board_rect, pos_on_perimeter)
            angle = rng.uniform(0, 2 * math.pi)
            length = rng.uniform(5, 15)
            end_point = (point[0] + length * math.cos(angle), point[1] + length * math.sin(angle))
            
            zap_color = (255, 255, 255, rng.randint(180, 255))
            pygame.draw.line(self.screen, zap_color, point, end_point, rng.randint(1, 2))

    def draw_grid(self) -> None:
        for y in range(0, self.board_height, GRID_SIZE):
            for x in range(0, self.board_width, GRID_SIZE):
                rect = pygame.Rect(
                    self.board_offset_x + x,
                    self.board_offset_y + y,
                    GRID_SIZE,
                    GRID_SIZE,
                )
                checker = ((x // GRID_SIZE) + (y // GRID_SIZE)) % 2
                base = 24 + checker * 6
                base_color = (base + 6, base + 4, base + 10)
                pygame.draw.rect(self.screen, base_color, rect)

                top_edge = (rect.left, rect.top, rect.width, 4)
                left_edge = (rect.left, rect.top, 4, rect.height)
                bottom_edge = (rect.left, rect.bottom - 3, rect.width, 3)
                right_edge = (rect.right - 3, rect.top, 3, rect.height)
                pygame.draw.rect(self.screen, (base + 18, base + 16, base + 24), top_edge)
                pygame.draw.rect(self.screen, (base + 14, base + 12, base + 20), left_edge)
                pygame.draw.rect(self.screen, (base - 4, base - 6, base), bottom_edge)
                pygame.draw.rect(self.screen, (base - 2, base - 4, base + 2), right_edge)

    def draw_food(self) -> None:
        center = self._board_to_screen(
            (self.food[0] + GRID_SIZE / 2, self.food[1] + GRID_SIZE / 2)
        )
        center_int = (int(round(center[0])), int(round(center[1])))
        glow_size = GRID_SIZE * 2
        glow_surface = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
        pygame.draw.circle(
            glow_surface,
            (FRUIT_COLOR[0], FRUIT_COLOR[1], FRUIT_COLOR[2], 80),
            (glow_size // 2, glow_size // 2),
            glow_size // 2,
        )
        pygame.draw.circle(
            glow_surface,
            (FRUIT_COLOR[0], FRUIT_COLOR[1], FRUIT_COLOR[2], 120),
            (glow_size // 2, glow_size // 2),
            glow_size // 3,
        )
        self.screen.blit(glow_surface, (center_int[0] - glow_size // 2, center_int[1] - glow_size // 2))

        fruit_surface = pygame.Surface((GRID_SIZE * 2, GRID_SIZE * 2), pygame.SRCALPHA)
        fruit_rect = fruit_surface.get_rect(center=center_int)
        base_radius = GRID_SIZE // 2 - 2
        pygame.draw.circle(fruit_surface, (5, 5, 10, 160), (fruit_surface.get_width() // 2 + 4, fruit_surface.get_height() // 2 + 6), base_radius + 5)
        pygame.draw.circle(fruit_surface, FRUIT_COLOR, (fruit_surface.get_width() // 2, fruit_surface.get_height() // 2), base_radius)
        mid_color = (
            min(255, int(FRUIT_COLOR[0] * 1.05)),
            min(255, int(FRUIT_COLOR[1] * 1.05)),
            min(255, int(FRUIT_COLOR[2] * 1.05)),
        )
        pygame.draw.circle(fruit_surface, mid_color, (fruit_surface.get_width() // 2, fruit_surface.get_height() // 2), base_radius - 4)
        pygame.draw.circle(
            fruit_surface,
            HEAD_HIGHLIGHT,
            (fruit_surface.get_width() // 2 - 5, fruit_surface.get_height() // 2 - 5),
            base_radius // 2,
        )
        highlight_rect = pygame.Rect(0, 0, base_radius, base_radius // 2)
        highlight_rect.center = (fruit_surface.get_width() // 2 - base_radius // 3, fruit_surface.get_height() // 2 - base_radius // 2)
        pygame.draw.ellipse(fruit_surface, (255, 255, 255, 140), highlight_rect)
        self.screen.blit(fruit_surface, fruit_rect)

        stem_width = max(4, GRID_SIZE // 6)
        stem_height = max(8, GRID_SIZE // 2)
        stem_rect = pygame.Rect(0, 0, stem_width, stem_height)
        stem_rect.midbottom = (center_int[0], center_int[1] - base_radius + 4)
        pygame.draw.rect(self.screen, (40, 20, 20), stem_rect.move(2, 2), border_radius=stem_width // 2)
        pygame.draw.rect(self.screen, (90, 170, 110), stem_rect, border_radius=stem_width // 2)
        leaf = [
            (stem_rect.centerx, stem_rect.top - stem_height // 3),
            (stem_rect.centerx + stem_width * 2, stem_rect.top + stem_height // 3),
            (stem_rect.centerx, stem_rect.top + stem_height // 2),
        ]
        pygame.draw.polygon(self.screen, (50, 180, 120), leaf)

    def draw_bonus(self) -> None:
        if not self.bonus:
            return
        pos = self.bonus["pos"]
        center = self._board_to_screen((pos[0] + GRID_SIZE / 2, pos[1] + GRID_SIZE / 2))
        center_int = (int(round(center[0])), int(round(center[1])))
        radius = GRID_SIZE // 2
        pygame.draw.circle(self.screen, (5, 5, 10), (center_int[0] + 5, center_int[1] + 8), radius + 6)
        pygame.draw.circle(self.screen, self.bonus["color"], center_int, radius + 2)
        pygame.draw.circle(self.screen, BONUS_RING, center_int, radius - 2, width=2)
        ratio = 0.0 if self.bonus["max_life"] == 0 else max(0.0, self.bonus["life"] / self.bonus["max_life"])
        arc_radius = radius + 10
        arc_rect = pygame.Rect(
            center_int[0] - arc_radius,
            center_int[1] - arc_radius,
            arc_radius * 2,
            arc_radius * 2,
        )
        pygame.draw.arc(
            self.screen,
            BONUS_RING,
            arc_rect,
            -math.pi / 2,
            -math.pi / 2 + ratio * math.tau,
            4,
        )
        label = self.font.render("B", True, BACKGROUND)
        label_rect = label.get_rect(center=center_int)
        self.screen.blit(label, label_rect)

    def draw_snake(self) -> None:
        if not self.snake:
            return

        centers = [(s[0] + GRID_SIZE / 2, s[1] + GRID_SIZE / 2) for s in self.snake]
        smoothed_centers = self._smoothed_centers(centers)
        self._render_classic_snake(smoothed_centers)

    def _render_classic_snake(self, smoothed_centers: List[Tuple[float, float]]) -> None:
        if not smoothed_centers:
            return
        current = self.current_skin()
        palette: Dict[str, Tuple[int, int, int]] = (
            current.get("palette", {}) if isinstance(current, dict) else {}
        )
        shape: Dict[str, float] = (
            current.get("shape", {}) if isinstance(current, dict) else {}
        )
        body_color = palette.get("body", SNAKE_BODY)
        accent_color = palette.get("accent", SNAKE_ACCENT)
        iris_color = palette.get("iris", (248, 232, 168))
        pupil_color = palette.get("pupil", SNAKE_EYE)
        highlight_color = palette.get("highlight", HEAD_HIGHLIGHT)
        spine_color = palette.get("spine", _shift_color(body_color, 30))
        shadow_color = palette.get("shadow", SNAKE_BODY_SHADOW)
        tongue_color = palette.get("tongue", FRUIT_COLOR)
        body_scale = shape.get("body_scale", 0.72)
        accent_scale = shape.get("accent_scale", 0.45)
        highlight_scale = shape.get("highlight_scale", 0.22)
        head_scale = shape.get("head_scale", 1.0)
        segment_scale = shape.get("segment_scale", 0.36)
        tail_scale = shape.get("tail_scale", 0.85)
        tongue_scale = shape.get("tongue_scale", 1.0)
        unwrapped_points = self._unwrap_points(smoothed_centers)
        direction = self._render_direction()
        dir_x, dir_y = direction.vector
        body_width_base = max(8, int(GRID_SIZE * body_scale))
        horizontal_scale = 0.85 if dir_x != 0 else 1.0
        main_body_width = max(6, int(body_width_base * (1.15 if dir_y != 0 else horizontal_scale)))
        accent_width = max(0, int(main_body_width * accent_scale))
        highlight_width = max(0, int(main_body_width * highlight_scale))
        if len(unwrapped_points) > 1:
            for wrap_x, wrap_y in self._wrap_offsets(unwrapped_points):
                wrapped = [(cx + wrap_x, cy + wrap_y) for cx, cy in unwrapped_points]
                render_points = [
                    (int(round(px)), int(round(py)))
                    for px, py in (self._board_to_screen(point) for point in wrapped)
                ]
                shadow_points = [(x + 4, y + 6) for x, y in render_points]
                pygame.draw.lines(self.screen, (5, 5, 10), False, shadow_points, main_body_width + 8)
                pygame.draw.lines(self.screen, shadow_color, False, render_points, main_body_width + 4)
                pygame.draw.lines(self.screen, body_color, False, render_points, main_body_width)
                if accent_width > 0 and accent_color:
                    pygame.draw.lines(self.screen, accent_color, False, render_points, accent_width)
                if highlight_width > 0:
                    pygame.draw.lines(self.screen, spine_color, False, render_points, max(1, highlight_width))

        segment_radius = max(5, int(GRID_SIZE * segment_scale))
        for idx, point in enumerate(smoothed_centers[1:-1], start=1):
            wrapped = self._wrap_point(point)
            screen_point = self._board_to_screen(wrapped)
            color = accent_color if idx % 2 == 0 else body_color
            pygame.draw.circle(
                self.screen,
                color,
                (int(round(screen_point[0])), int(round(screen_point[1]))),
                max(2, segment_radius // 3),
            )

        head_center = self._wrap_point(smoothed_centers[0])
        head_center = self._board_to_screen(head_center)
        head_radius = max(segment_radius + 4, int(GRID_SIZE * 0.5 * head_scale) + 2)
        tongue_origin: Optional[Tuple[float, float]] = None
        direction = self._render_direction()
        dir_x, dir_y = direction.vector
        if dir_x != 0:
            head_width = int(head_radius * 2 * 1.05)
            head_height = int(head_radius * 2 * 0.95)
            head_rect = pygame.Rect(0, 0, head_width, head_height)
            head_rect.center = (int(round(head_center[0])), int(round(head_center[1])))
            shadow_rect = head_rect.move(4, 6)
            pygame.draw.ellipse(self.screen, (5, 5, 10), shadow_rect)
            pygame.draw.ellipse(self.screen, body_color, head_rect)
            accent_rect = head_rect.inflate(-max(2, int(head_width * 0.18)), -max(2, int(head_height * 0.18)))
            pygame.draw.ellipse(self.screen, accent_color, accent_rect, width=max(2, int(head_radius * 0.25)))
            highlight_rect = head_rect.inflate(-max(4, int(head_width * 0.45)), -max(4, int(head_height * 0.55)))
            if highlight_rect.width > 0 and highlight_rect.height > 0:
                pygame.draw.ellipse(self.screen, spine_color, highlight_rect, width=2)
                arc_rect = head_rect.inflate(-int(head_width * 0.35), -int(head_height * 0.4))
                if arc_rect.width > 0 and arc_rect.height > 0:
                    start_angle = math.pi * (0.2 if dir_x > 0 else 0.8)
                    pygame.draw.arc(self.screen, highlight_color, arc_rect, start_angle, start_angle + math.pi * 0.8, 2)
            snout_length = head_radius * 0.72
            snout_height = max(6, int(head_radius * 0.55))
            snout_base = (
                head_rect.centerx + dir_x * (head_width // 2 - 3),
                head_rect.centery,
            )
            snout_tip = (snout_base[0] + dir_x * snout_length, snout_base[1])
            snout_points = [
                (snout_base[0], snout_base[1] - snout_height // 2),
                snout_tip,
                (snout_base[0], snout_base[1] + snout_height // 2),
            ]
            pygame.draw.polygon(self.screen, body_color, snout_points)
            pygame.draw.line(
                self.screen,
                accent_color,
                (snout_base[0], snout_base[1] - snout_height // 3),
                snout_tip,
                max(1, int(head_radius * 0.15)),
            )
            tongue_origin = (snout_tip[0] + dir_x * 2, snout_tip[1])
        else:
            pygame.draw.circle(
                self.screen,
                (5, 5, 10),
                (int(head_center[0] + 4), int(head_center[1] + 6)),
                head_radius + 3,
            )
            pygame.draw.circle(
                self.screen,
                body_color,
                (int(round(head_center[0])), int(round(head_center[1]))),
                head_radius,
            )
            pygame.draw.circle(
                self.screen,
                accent_color,
                (int(round(head_center[0])), int(round(head_center[1]))),
                head_radius - 4,
                3,
            )
            pygame.draw.circle(
                self.screen,
                spine_color,
                (int(round(head_center[0])), int(round(head_center[1]))),
                max(2, head_radius - 8),
                2,
            )

        eye_offset = GRID_SIZE * 0.22
        eye_forward = GRID_SIZE * 0.26
        if dir_x != 0:
            vertical_offset = head_radius * 0.42
            eye_focus = (
                head_center[0] + dir_x * (eye_forward + head_radius * 0.2),
                head_center[1] - vertical_offset,
            )
            eyes = [eye_focus]
        else:
            eyes = [
                (head_center[0] - eye_offset, head_center[1] + dir_y * eye_forward),
                (head_center[0] + eye_offset, head_center[1] + dir_y * eye_forward),
            ]
        iris_radius = max(4, int(GRID_SIZE * 0.18))
        pupil_radius = max(2, iris_radius - 2)
        for eye in eyes:
            center = (int(round(eye[0])), int(round(eye[1])))
            pygame.draw.circle(self.screen, (5, 5, 10), (center[0] + 2, center[1] + 3), iris_radius + 1)
            pygame.draw.circle(self.screen, iris_color, center, iris_radius)
            pygame.draw.circle(self.screen, pupil_color, center, pupil_radius)
            pygame.draw.circle(self.screen, highlight_color, (center[0] - 2, center[1] - 2), max(1, pupil_radius - 2))

        self._draw_snake_tongue(head_center, direction, tongue_color, scale=tongue_scale, origin=tongue_origin)

        if len(self.snake) > 1:
            tail_center = self._wrap_point(smoothed_centers[-1])
            tail_center = self._board_to_screen(tail_center)
            tail_radius = max(4, int(segment_radius * tail_scale))
            pygame.draw.circle(
                self.screen,
                (5, 5, 10),
                (int(tail_center[0] + 3), int(tail_center[1] + 4)),
                tail_radius + 3,
            )
            pygame.draw.circle(
                self.screen,
                shadow_color,
                (int(round(tail_center[0])), int(round(tail_center[1]))),
                tail_radius + 1,
            )
            pygame.draw.circle(
                self.screen,
                body_color,
                (int(round(tail_center[0])), int(round(tail_center[1]))),
                tail_radius,
            )

    def draw_obstacles(self) -> None:
        if not self.obstacles:
            return

        for pos in self.obstacles:
            ticks = pygame.time.get_ticks()
            rng = random.Random()
            
            center = self._board_to_screen((pos[0] + GRID_SIZE / 2, pos[1] + GRID_SIZE / 2))
            center_int = (int(round(center[0])), int(round(center[1])))
            
            # Gunakan seed yang konsisten untuk posisi, tapi berubah seiring waktu untuk animasi
            rng.seed(id(pos) + ticks // 250)

            # Tentukan orientasi dan panjang garis
            is_horizontal = rng.choice([True, False])
            line_length = GRID_SIZE * rng.uniform(2.0, 4.0)
            
            if is_horizontal:
                p1 = (center_int[0] - line_length / 2, center_int[1])
                p2 = (center_int[0] + line_length / 2, center_int[1])
            else:
                p1 = (center_int[0], center_int[1] - line_length / 2)
                p2 = (center_int[0], center_int[1] + line_length / 2)

            # 1. Partikel Energi di sekitar
            for i in range(8):
                rng.seed(id(pos) + i * 313 + ticks // 100)
                if rng.random() < 0.4:
                    continue
                offset_angle = rng.uniform(0, 2 * math.pi)
                offset_dist = rng.uniform(GRID_SIZE * 0.5, GRID_SIZE * 2.5)
                particle_pos = (center_int[0] + math.cos(offset_angle) * offset_dist, center_int[1] + math.sin(offset_angle) * offset_dist)
                particle_radius = rng.randint(1, 3)
                particle_alpha = rng.randint(50, 150)
                particle_color = rng.choice([(200, 180, 255), (180, 220, 255), (255, 255, 255)])
                pygame.draw.circle(self.screen, (*particle_color, particle_alpha), particle_pos, particle_radius)

            # 2. Aura Bercahaya Berlapis
            pulse = (math.sin(ticks * 0.007 + rng.random()) + 1) / 2
            # Lapisan luar yang lebih redup
            outer_aura_width = int(18 + pulse * 12)
            outer_aura_alpha = int(40 + pulse * 30)
            pygame.draw.line(self.screen, (80, 60, 200, outer_aura_alpha), p1, p2, outer_aura_width)
            # Lapisan dalam yang lebih terang
            inner_aura_width = int(10 + pulse * 6)
            inner_aura_alpha = int(80 + pulse * 50)
            pygame.draw.line(self.screen, (150, 130, 255, inner_aura_alpha), p1, p2, inner_aura_width)

            # 3. Garis Inti yang Solid
            pygame.draw.line(self.screen, (230, 220, 255), p1, p2, 4)
            pygame.draw.line(self.screen, (255, 255, 255), p1, p2, 2)

            # 4. Titik Cahaya di Tengah Garis
            core_pulse = (math.sin(ticks * 0.01 + rng.random()) + 1) / 2
            # Lingkaran aura di tengah
            core_aura_radius = int(GRID_SIZE * 0.4 + core_pulse * 5)
            core_aura_alpha = int(100 + core_pulse * 70)
            pygame.draw.circle(self.screen, (200, 220, 255, core_aura_alpha), center_int, core_aura_radius)
            # Inti yang terang
            pygame.draw.circle(self.screen, (255, 255, 255), center_int, int(GRID_SIZE * 0.15))

            # 5. Titik Cahaya Berkilauan (Glints)
            num_glints = 4
            for i in range(num_glints):
                # Gunakan seed yang berubah cepat untuk efek kedipan
                rng.seed(id(pos) + ticks // 50 + i * 251)
                if rng.random() > 0.15: # Hanya muncul sesekali
                    continue
                
                lerp_factor = rng.random()
                glint_x = p1[0] + (p2[0] - p1[0]) * lerp_factor
                glint_y = p1[1] + (p2[1] - p1[1]) * lerp_factor
                
                glint_size = rng.randint(2, 5)
                glint_alpha = rng.randint(180, 255)
                pygame.draw.line(self.screen, (255, 255, 255, glint_alpha), (glint_x - glint_size, glint_y), (glint_x + glint_size, glint_y), 1)
                pygame.draw.line(self.screen, (255, 255, 255, glint_alpha), (glint_x, glint_y - glint_size), (glint_x, glint_y + glint_size), 1)

            # 6. Efek Petir yang Lebih Dinamis
            num_zaps = 7
            for i in range(num_zaps):
                rng.seed(id(pos) + ticks // 70 + i * 101)
                if rng.random() > 0.6:
                    continue
                
                lerp_factor = rng.random()
                zap_start_x = p1[0] + (p2[0] - p1[0]) * lerp_factor
                zap_start_y = p1[1] + (p2[1] - p1[1]) * lerp_factor
                zap_start = (zap_start_x, zap_start_y)

                angle = rng.uniform(0, 2 * math.pi)
                length = rng.uniform(6, 18)
                zap_end = (zap_start[0] + length * math.cos(angle), zap_start[1] + length * math.sin(angle))
                
                zap_color = (255, 255, 255, rng.randint(180, 255))
                zap_width = rng.randint(1, 3)
                pygame.draw.line(self.screen, zap_color, zap_start, zap_end, zap_width)

                # Tambahkan percabangan petir
                if rng.random() < 0.3:
                    branch_angle = angle + rng.uniform(-0.8, 0.8)
                    branch_length = length * rng.uniform(0.4, 0.7)
                    branch_end = (zap_end[0] + branch_length * math.cos(branch_angle), zap_end[1] + branch_length * math.sin(branch_angle))
                    pygame.draw.line(self.screen, zap_color, zap_end, branch_end, 1)

    def _tongue_wave(self) -> float:
        ticks = pygame.time.get_ticks()
        return (math.sin(ticks * 0.012) + 1.0) / 2.0

    def _draw_snake_tongue(
        self,
        head_center: Tuple[float, float],
        direction: Direction,
        color: Tuple[int, int, int],
        scale: float,
        origin: Optional[Tuple[float, float]] = None,
    ) -> None:
        flick = self._tongue_wave()
        if flick <= 0.25:
            return
        dir_x, dir_y = direction.vector
        if dir_x == 0 and dir_y == 0:
            dir_y = -1
        if origin is not None:
            start = origin
        else:
            base_offset = GRID_SIZE * 0.18
            start = (head_center[0] + dir_x * base_offset, head_center[1] + dir_y * base_offset)
        length = (GRID_SIZE * 0.25 + GRID_SIZE * 0.45 * flick) * scale
        tip = (start[0] + dir_x * length, start[1] + dir_y * length)
        fork = GRID_SIZE * 0.12 * scale
        if dir_x == 0:
            fork_offset = (fork, 0)
        else:
            fork_offset = (0, fork)
        pygame.draw.line(
            self.screen,
            color,
            (int(round(start[0])), int(round(start[1]))),
            (int(round(tip[0])), int(round(tip[1]))),
            max(1, int(GRID_SIZE * 0.12)),
        )

    def _get_point_on_rect_perimeter(self, rect: pygame.Rect, distance: float) -> Tuple[float, float]:
        w, h = rect.width, rect.height
        perimeter = 2 * (w + h)
        d = distance % perimeter

        if d < w: # Top edge
            return rect.left + d, rect.top
        d -= w
        if d < h: # Right edge
            return rect.right, rect.top + d
        d -= h
        if d < w: # Bottom edge
            return rect.right - d, rect.bottom
        d -= w
        # Left edge
        return rect.left, rect.bottom - d



        fork_points = [
            (tip[0], tip[1]),
            (tip[0] + fork_offset[0], tip[1] + fork_offset[1]),
            (tip[0] - fork_offset[0], tip[1] - fork_offset[1]),
        ]
        pygame.draw.polygon(
            self.screen,
            color,
            [(int(round(px)), int(round(py))) for px, py in fork_points],
        )

    def _board_to_screen(self, point: Tuple[float, float]) -> Tuple[float, float]:
        return (point[0] + self.board_offset_x, point[1] + self.board_offset_y)

    def _segment_direction(self, index: int) -> Direction:
        if index == 0:
            return self._render_direction()
        prev_x, prev_y = self.snake[index - 1]
        cur_x, cur_y = self.snake[index]
        dx = prev_x - cur_x
        dy = prev_y - cur_y
        normalized = (
            0 if dx == 0 else int(dx / abs(dx)),
            0 if dy == 0 else int(dy / abs(dy)),
        )
        for direction in Direction:
            if direction.vector == normalized:
                return direction
        return self.direction

    def _render_direction(self) -> Direction:
        if self.next_direction != self.direction and self.move_progress >= GRID_SIZE * 0.5:
            return self.next_direction
        return self.direction

    def _smoothed_centers(self, centers: List[Tuple[int, int]]) -> List[Tuple[float, float]]:
        smoothed: List[Tuple[float, float]] = []
        for index, center in enumerate(centers):
            if index == 0:
                direction = self._render_direction()
            else:
                direction = self._segment_direction(index)
            dx, dy = direction.vector
            smoothed.append(
                (
                    center[0] + dx * self.move_progress,
                    center[1] + dy * self.move_progress,
                )
            )
        return smoothed

    def _unwrap_points(self, points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        if not points or len(points) < 2 or self.current_level()[0] != "Easy":
            return points

        unwrapped = [points[0]]
        threshold_x = self.board_width * 0.8
        threshold_y = self.board_height * 0.8
        offset_x, offset_y = 0.0, 0.0

        for i in range(1, len(points)):
            dx = points[i][0] - points[i - 1][0]
            dy = points[i][1] - points[i - 1][1]

            if dx > threshold_x:
                offset_x -= self.board_width
            elif dx < -threshold_x:
                offset_x += self.board_width
            if dy > threshold_y:
                offset_y -= self.board_height
            elif dy < -threshold_y:
                offset_y += self.board_height

            unwrapped.append((points[i][0] + offset_x, points[i][1] + offset_y))
        return unwrapped

    def _wrap_offsets(self, points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        if not points or self.current_level()[0] != "Easy":
            return [(0.0, 0.0)]
        offsets = {(0.0, 0.0)}
        for x, y in points:
            if x < 0:
                offsets.add((self.board_width, 0.0))
            elif x >= self.board_width:
                offsets.add((-self.board_width, 0.0))
            if y < 0:
                offsets.add((0.0, self.board_height))
            elif y >= self.board_height:
                offsets.add((0.0, -self.board_height))
        # Handle corners
        if (self.board_width, 0.0) in offsets and (0.0, self.board_height) in offsets:
            offsets.add((self.board_width, self.board_height))
        if (-self.board_width, 0.0) in offsets and (0.0, self.board_height) in offsets:
            offsets.add((-self.board_width, self.board_height))
        if (self.board_width, 0.0) in offsets and (0.0, -self.board_height) in offsets:
            offsets.add((self.board_width, -self.board_height))
        if (-self.board_width, 0.0) in offsets and (0.0, -self.board_height) in offsets:
            offsets.add((-self.board_width, -self.board_height))
        return list(offsets)

    def _wrap_point(self, point: Tuple[float, float]) -> Tuple[float, float]:
        if self.current_level()[0] != "Easy":
            return point
        return (point[0] % self.board_width, point[1] % self.board_height)

    def _score_panel_rect(self) -> pygame.Rect:
        hud_height = 120
        hud_width = min(420, max(280, self.viewport_width - 200))
        hud_x = (self.viewport_width - hud_width) // 2
        hud_target_y = self.board_rect.top - hud_height - 20
        top_margin = 40
        hud_y = max(top_margin, min(hud_target_y, self.viewport_height - hud_height - 20))
        return pygame.Rect(hud_x, hud_y, hud_width, hud_height)

    def _mac_notch_rect(self) -> pygame.Rect:
        notch_height = min(140, max(80, self.viewport_height // 10))
        notch_width = min(260, max(140, int(self.viewport_width * 0.28)))
        notch_x = (self.viewport_width - notch_width) // 2
        return pygame.Rect(notch_x, 0, notch_width, notch_height)

    def draw_score(self) -> None:
        panel_rect = self._score_panel_rect()
        hud_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        hud_width = panel_rect.width
        hud_height = panel_rect.height
        panel_radius = 32
 
        gradient = pygame.Surface((hud_width, hud_height), pygame.SRCALPHA)
        top_col = (*HUD_PANEL, 90)
        bottom_col = (HUD_PANEL[0] + 14, HUD_PANEL[1] + 14, HUD_PANEL[2] + 14, 85)
        span = max(1, hud_height - 1)
        for y in range(hud_height):
            t = y / span
            color = (
                int(top_col[0] + (bottom_col[0] - top_col[0]) * t),
                int(top_col[1] + (bottom_col[1] - top_col[1]) * t),
                int(top_col[2] + (bottom_col[2] - top_col[2]) * t),
                int(top_col[3] + (bottom_col[3] - top_col[3]) * t),
            )
            pygame.draw.line(gradient, color, (0, y), (hud_width, y))

        mask = pygame.Surface((hud_width, hud_height), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=panel_radius)
        gradient.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        hud_surface.blit(gradient, (0, 0))
        pygame.draw.rect(hud_surface, HUD_BORDER, hud_surface.get_rect(), width=2, border_radius=panel_radius)
 
        panel_padding = 32

        def clamp_center_x(rect: pygame.Rect, text_width: int, side_margin: int = 16) -> int:
            centered = rect.centerx - text_width // 2
            min_x = rect.left + side_margin
            max_x = rect.right - side_margin - text_width
            if max_x < min_x:
                return rect.left + max(0, (rect.width - text_width) // 2)
            return max(min_x, min(centered, max_x))
        stats = [
            ("Skor", f"{self.score:03d}"),
            ("Level", self.current_level()[0]),
            ("Mode", self.current_speed_mode()[0]),
        ]
        block_gap = 16
        inner_width = hud_width - panel_padding * 2
        block_width = (inner_width - block_gap * (len(stats) - 1)) // len(stats)
        block_height = 52
        block_y = 22
        for index, (label, value) in enumerate(stats):
            block_x = panel_padding + index * (block_width + block_gap)
            block_rect = pygame.Rect(block_x, block_y, block_width, block_height)
            pygame.draw.rect(hud_surface, (36, 40, 58), block_rect, border_radius=18)
            pygame.draw.rect(hud_surface, (80, 86, 120), block_rect, width=1, border_radius=18)

            label_text = self.small_font.render(label.upper(), True, HEAD_HIGHLIGHT)
            value_text = self.score_font.render(value, True, TEXT_COLOR)
            max_text_width = block_rect.width - 32
            if value_text.get_width() > max_text_width:
                value_text = self.small_font.render(value, True, TEXT_COLOR)

            text_gap = 0
            total_height = label_text.get_height() + value_text.get_height() + text_gap
            min_margin = 10
            desired_top = block_rect.centery - total_height // 2
            min_top = block_rect.top + min_margin
            max_top = block_rect.bottom - total_height - min_margin
            if max_top >= min_top:
                text_top = max(min_top, min(desired_top, max_top))
            else:
                text_top = block_rect.top + max(0, (block_rect.height - total_height) // 2)
            label_x = clamp_center_x(block_rect, label_text.get_width())
            value_x = clamp_center_x(block_rect, value_text.get_width())
            hud_surface.blit(label_text, (label_x, text_top))
            hud_surface.blit(value_text, (value_x, text_top + label_text.get_height() + text_gap))

        if self.bonus:
            status = f"Bonus {self.bonus['name']}"
            progress_ratio = (
                0.0 if self.bonus["max_life"] == 0 else self.bonus["life"] / self.bonus["max_life"]
            )
            bar_color = self.bonus["color"]
        elif self.active_bonus_timer > 0 and self.active_bonus_message:
            status = self.active_bonus_message
            progress_ratio = 1.0
            bar_color = BONUS_PRIMARY
        else:
            goal = max(1, self.bonus_spawn_goal)
            status = f"Bonus berikutnya: {self.bonus_progress}/{self.bonus_spawn_goal}"
            progress_ratio = min(1.0, self.bonus_progress / goal)
            bar_color = FRUIT_COLOR

        status_top = block_y + block_height + 12
        icon_radius = 16
        icon_gap = 12
        status_text = self.font.render(status, True, TEXT_COLOR)
        combined_width = icon_radius * 2 + icon_gap + status_text.get_width()
        combined_start = max(panel_padding, (hud_width - combined_width) // 2)
        icon_center = (combined_start + icon_radius, status_top + icon_radius)
        text_pos = (
            icon_center[0] + icon_radius + icon_gap,
            icon_center[1] - status_text.get_height() // 2,
        )
        pygame.draw.circle(hud_surface, bar_color, icon_center, icon_radius)
        lightning = [
            (icon_center[0] - 6, icon_center[1] - 6),
            (icon_center[0] + 2, icon_center[1] - 12),
            (icon_center[0] - 1, icon_center[1] - 2),
            (icon_center[0] + 6, icon_center[1] + 2),
            (icon_center[0], icon_center[1] + 10),
        ]
        pygame.draw.polygon(hud_surface, BACKGROUND, lightning)
        hud_surface.blit(status_text, text_pos)

        bar_top = status_top + icon_radius * 2 + 4
        bar_rect = pygame.Rect(panel_padding, bar_top, hud_width - panel_padding * 2, 16)
        pygame.draw.rect(hud_surface, (34, 38, 58), bar_rect, border_radius=10)

        if not self.bonus and not (self.active_bonus_timer > 0 and self.active_bonus_message):
            goal = max(1, self.bonus_spawn_goal)
            if goal > 1:
                for i in range(1, goal):
                    marker_x = bar_rect.left + int(bar_rect.width * (i / goal))
                    pygame.draw.line(hud_surface, (50, 55, 80), (marker_x, bar_rect.top), (marker_x, bar_rect.bottom), 1)

        fill_width = int(bar_rect.width * progress_ratio)
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_rect.left, bar_rect.top, fill_width, bar_rect.height)
            pygame.draw.rect(hud_surface, bar_color, fill_rect, border_radius=10)
        pygame.draw.rect(hud_surface, (88, 92, 120), bar_rect, width=1, border_radius=10)

        shadow_surface = pygame.Surface((hud_width, hud_height), pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_surface,
            (0, 0, 0, 70),
            shadow_surface.get_rect(),
            border_radius=panel_radius + 8,
        )
        self.screen.blit(shadow_surface, (panel_rect.x + 6, panel_rect.y + 16))
        self.screen.blit(hud_surface, panel_rect.topleft)

    def run(self) -> None:
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                else:
                    running = self.handle_event(event)
                    if not running:
                        break

            if not running:
                break

            if self.state == GameState.PLAYING and not self.exit_confirmation_active:
                self.update()

            self.screen.fill(BACKGROUND)
            if self.state == GameState.MENU:
                self.draw_menu()
            elif self.state == GameState.SETTINGS:
                self.draw_settings()
            else:
                self.draw_playfield()

            if self.exit_confirmation_active:
                self.draw_exit_confirmation()

            pygame.display.flip()
            self.clock.tick(FRAMERATE)

        pygame.quit()

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type != pygame.KEYDOWN:
            return True

        if self.exit_confirmation_active:
            return self._handle_exit_confirmation_event(event)

        if event.key == pygame.K_ESCAPE:
            if self.state == GameState.SETTINGS:
                self.audio_manager.play_sound("ui_back")
                self.return_to_menu()
                return True
            if self.state in (GameState.PLAYING, GameState.PAUSED):
                self.audio_manager.play_sound("ui_back")
                self.return_to_menu()
                return True
            self.audio_manager.play_sound("ui_back")
            self._begin_exit_confirmation()
            return True

        if self.state == GameState.MENU:
            return self._handle_menu_event(event)
        if self.state == GameState.SETTINGS:
            return self._handle_settings_event(event)
        if self.state == GameState.PLAYING:
            return self._handle_play_event(event)
        if self.state == GameState.PAUSED:
            return self._handle_paused_event(event)
        return True

    def _begin_exit_confirmation(self) -> None:
        self.exit_confirmation_active = True
        self.exit_confirm_selection = 1

    def _cancel_exit_confirmation(self) -> None:
        self.exit_confirmation_active = False
        self.exit_confirm_selection = 1

    def _handle_exit_confirmation_event(self, event: pygame.event.Event) -> bool:
        if event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_UP, pygame.K_w):
            if self.exit_confirm_selection != 0:
                self.exit_confirm_selection = 0
                self.audio_manager.play_sound("ui_toggle")
            return True
        if event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_DOWN, pygame.K_s):
            if self.exit_confirm_selection != 1:
                self.exit_confirm_selection = 1
                self.audio_manager.play_sound("ui_toggle")
            return True
        if event.key == pygame.K_TAB:
            self.exit_confirm_selection = 1 - self.exit_confirm_selection
            self.audio_manager.play_sound("ui_toggle")
            return True
        if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_y):
            if event.key == pygame.K_y:
                self.exit_confirm_selection = 0
            if self.exit_confirm_selection == 0:
                self.audio_manager.play_sound("ui_back")
                self._cancel_exit_confirmation()
                return False
            self.audio_manager.play_sound("ui_tab")
            self._cancel_exit_confirmation()
            return True
        if event.key in (pygame.K_ESCAPE, pygame.K_n):
            self.audio_manager.play_sound("ui_back")
            self._cancel_exit_confirmation()
            return True
        return True

    def _handle_menu_event(self, event: pygame.event.Event) -> bool:
        if event.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.start_game()
        elif event.key in (pygame.K_s, pygame.K_TAB):
            self.audio_manager.play_sound("ui_tab")
            self.enter_settings()
        return True
    
    def _handle_settings_event(self, event: pygame.event.Event) -> bool:
        option_count = self._settings_option_count()
        if event.key == pygame.K_RETURN:
            self.start_game()
        elif event.key in (pygame.K_BACKSPACE, pygame.K_m):
            self.return_to_menu()
        elif event.key in (pygame.K_UP, pygame.K_w):
            self.settings_selection = (self.settings_selection - 1) % option_count
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.settings_selection = (self.settings_selection + 1) % option_count
        elif event.key in (pygame.K_LEFT, pygame.K_a):
            self._adjust_setting(-1)
        elif event.key in (pygame.K_RIGHT, pygame.K_d):
            self._adjust_setting(1)
        return True

    def _settings_option_count(self) -> int: # This method is now simpler
        return 2 + (1 if SNAKE_SKINS else 0)

    def _handle_play_event(self, event: pygame.event.Event) -> bool:
        if event.key in (pygame.K_UP, pygame.K_w):
            self.turn(Direction.UP)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.turn(Direction.DOWN)
        elif event.key in (pygame.K_LEFT, pygame.K_a):
            self.turn(Direction.LEFT)
        elif event.key in (pygame.K_RIGHT, pygame.K_d):
            self.turn(Direction.RIGHT)
        elif event.key == pygame.K_m:
            self.return_to_menu()
        elif event.key == pygame.K_p:
            self.audio_manager.play_sound("ui_pause")
            self.pause_game()
        elif event.key == pygame.K_o:
            self.enter_settings()
        return True

    def _handle_paused_event(self, event: pygame.event.Event) -> bool:
        if self.awaiting_restart:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.resume_game()
            return True

        if event.key in (pygame.K_p, pygame.K_RETURN, pygame.K_SPACE):
            if event.key == pygame.K_p:
                self.audio_manager.play_sound("ui_pause")
            self.resume_game()
        elif event.key == pygame.K_m:
            self.return_to_menu()
        elif event.key == pygame.K_o:
            self.enter_settings()
        return True

    def _adjust_setting(self, delta: int) -> None:
        if self.settings_selection == 0:
            previous = self.level_index
            self.level_index = (self.level_index + delta) % len(LEVELS)
            if self.level_index != previous:
                self.audio_manager.play_sound("ui_toggle")
        elif self.settings_selection == 1:
            previous = self.speed_mode_index
            self.speed_mode_index = (self.speed_mode_index + delta) % len(SPEED_MODES)
            if self.speed_mode_index != previous:
                self.audio_manager.play_sound("ui_toggle")
        elif SNAKE_SKINS:
            self._adjust_skin(delta)

    def _adjust_skin(self, delta: int) -> None:
        if not SNAKE_SKINS:
            return
        new_index = (self.skin_index + delta) % len(SNAKE_SKINS)
        if self.skin_index != new_index:
            self.skin_index = new_index
            self.audio_manager.play_sound("ui_toggle")

    def draw_menu(self) -> None:
        self.screen.blit(self.menu_background, (0, 0))
        width_limit = max(0, self.viewport_width - 120)
        height_limit = max(0, self.viewport_height - 120)
        desired_width = max(int(self.viewport_width * 0.72), 760)
        desired_height = max(int(self.viewport_height * 0.72), 600)
        panel_width = desired_width if width_limit == 0 else min(desired_width, width_limit)
        if width_limit:
            panel_width = max(panel_width, min(520, width_limit))
        panel_height = desired_height if height_limit == 0 else min(desired_height, height_limit)
        if height_limit:
            panel_height = max(panel_height, min(520, height_limit))
        panel_rect = pygame.Rect(
            (self.viewport_width - panel_width) // 2,
            (self.viewport_height - panel_height) // 2,
            panel_width,
            panel_height,
        )
        pygame.draw.rect(self.screen, MENU_PANEL_BORDER, panel_rect, border_radius=32, width=2)
        panel_inner = panel_rect.inflate(-18, -18)
        pygame.draw.rect(self.screen, MENU_PANEL, panel_inner, border_radius=32)

        title = self.title_font.render("SNACKY SNAKE", True, HEAD_HIGHLIGHT)
        title = self.title_font.render("SNACKY SNAKE", True, HEAD_HIGHLIGHT)
        title_rect = title.get_rect(midtop=(panel_inner.centerx, panel_inner.top + 28))
        self.screen.blit(title, title_rect)

        grid_top = title_rect.bottom + 32
        footer_gap = 80
        available_height = max(0, panel_inner.bottom - grid_top - footer_gap)
        max_grid_height = max(0, panel_inner.bottom - grid_top - 40)
        grid_height = max(220, available_height)
        if max_grid_height:
            grid_height = min(grid_height, max_grid_height)
        grid_height = max(grid_height, 0)
        button_area = pygame.Rect(
            panel_inner.left + 42,
            grid_top,
            panel_inner.width - 84,
            grid_height,
        )
        self._draw_big_menu_grid(button_area)

        footer_lines = [
            "S / TAB • Buka Pengaturan",
            "ENTER / SPACE • Mulai game",
        ]
        footer_base = panel_inner.bottom - 28
        for idx, line in enumerate(footer_lines):
            text = self.small_font.render(line, True, TEXT_COLOR)
            rect = text.get_rect(midbottom=(panel_inner.centerx, footer_base - idx * 24))
            self.screen.blit(text, rect)

    def draw_settings(self) -> None:
        self.screen.blit(self.menu_background, (0, 0))
        card_rect = self._menu_card_rect()
        min_side_inner = max(1, min(card_rect.width, card_rect.height))
        panel_padding = max(30, min_side_inner // 18)
        panel_padding = min(panel_padding, (min_side_inner - 2) // 2)
        inner_card = self._draw_panel(card_rect, border_radius=int(min(card_rect.width, card_rect.height) * 0.12))
        content_rect = self._content_rect(inner_card, padding=panel_padding)

        title = self.title_font.render("Pengaturan", True, TEXT_COLOR)
        title_rect = title.get_rect(midtop=(content_rect.centerx, content_rect.top))
        self.screen.blit(title, title_rect)
                                                                
        

        description = self.font.render("Atur level dan kecepatan favoritmu.", True, HEAD_HIGHLIGHT)
        desc_rect = description.get_rect(midtop=(content_rect.centerx, title_rect.bottom + 12))
        self.screen.blit(description, desc_rect)

        options_area_top = int(desc_rect.bottom + 30)
        options_area_bottom = int(content_rect.bottom - 150)
        if options_area_bottom <= options_area_top:
            options_area_bottom = content_rect.bottom - 80

        options = [
            ("Level", self.current_level()[0]),
            ("Mode Speed", self.current_speed_mode()[0]),
        ]
        if SNAKE_SKINS:
            options.append(("Skin", self.current_skin()["name"]))
        option_rows = len(options)
        row_spacing = 18
        available_height = max(160, options_area_bottom - options_area_top)
        row_height = max(60, (available_height - (option_rows - 1) * row_spacing) // option_rows)

        current_top = options_area_top
        for idx, (label, value) in enumerate(options):
            row_rect = pygame.Rect(content_rect.left, current_top, content_rect.width, row_height)
            active = idx == self.settings_selection
            bg_color = FRUIT_COLOR if active else (44, 48, 62)
            text_color = BACKGROUND if active else TEXT_COLOR
            pygame.draw.rect(self.screen, bg_color, row_rect, border_radius=20)
            if not active:
                pygame.draw.rect(self.screen, MENU_PANEL_BORDER, row_rect, width=2, border_radius=20)

            label_text = self.menu_font.render(label, True, text_color)
            value_text = self.menu_font.render(value, True, text_color)

            if active:
                key_font = self.menu_font
                key_color = text_color
                key_padding = 20

                # Tombol Kiri ('A')
                left_key_text = key_font.render(" ", True, key_color)
                left_key_rect = left_key_text.get_rect(right=row_rect.right - value_text.get_width() - key_padding, centery=row_rect.centery)
                self.screen.blit(left_key_text, left_key_rect)

                # Tombol Kanan ('D')
                right_key_text = key_font.render(" ", True, key_color)
                right_key_rect = right_key_text.get_rect(left=row_rect.right - key_padding, centery=row_rect.centery)
                self.screen.blit(right_key_text, right_key_rect)

            self.screen.blit(label_text, (row_rect.x + 24, row_rect.centery - label_text.get_height() // 2))
            value_rect = value_text.get_rect(right=row_rect.right - 24, centery=row_rect.centery)
            self.screen.blit(value_text, value_rect)

            current_top += row_height + row_spacing

        helper_lines = [
            "W/S memilih menu • A/D ubah nilai",
            "ENTER mulai game • ESC kembali ke menu",
        ]
        info_y = options_area_bottom + 30
        for idx, line in enumerate(helper_lines):
            text = self.font.render(line, True, TEXT_COLOR)
            rect = text.get_rect(center=(content_rect.centerx, info_y + idx * 28)) 
            if rect.bottom > content_rect.bottom - 10:
                rect.bottom = content_rect.bottom - 10
                rect.centerx = content_rect.centerx
            self.screen.blit(text, rect)

    def draw_exit_confirmation(self) -> None:
        overlay = pygame.Surface((self.viewport_width, self.viewport_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        panel_width = min(480, self.viewport_width - 60)
        panel_height = 250
        panel_rect = pygame.Rect(0, 0, panel_width, panel_height)
        panel_rect.center = (self.viewport_width // 2, self.viewport_height // 2)

        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, MENU_PANEL, panel_surface.get_rect(), border_radius=28)
        pygame.draw.rect(panel_surface, MENU_PANEL_BORDER, panel_surface.get_rect(), width=3, border_radius=28)

        prompt = self.alert_font.render("Keluar dari game?", True, TEXT_COLOR)
        prompt_rect = prompt.get_rect(center=(panel_surface.get_width() // 2, 70))
        panel_surface.blit(prompt, prompt_rect)

        helper = self.small_font.render("ENTER untuk memilih • ESC untuk batal", True, HEAD_HIGHLIGHT)
        helper_rect = helper.get_rect(center=(panel_surface.get_width() // 2, prompt_rect.bottom + 30))
        panel_surface.blit(helper, helper_rect)

        button_width = 150
        button_height = 58
        button_gap = 34
        buttons = [("Yes", 0), ("No", 1)]
        total_width = button_width * len(buttons) + button_gap * (len(buttons) - 1)
        start_x = (panel_surface.get_width() - total_width) / 2
        button_y = panel_surface.get_height() - button_height - 42

        for label, index in buttons:
            button_rect = pygame.Rect(
                int(start_x + index * (button_width + button_gap)),
                button_y,
                button_width,
                button_height,
            )
            selected = index == self.exit_confirm_selection
            fill_color = BONUS_PRIMARY if selected else HUD_PANEL
            border_color = BONUS_RING if selected else HUD_BORDER
            text_color = BACKGROUND if selected else TEXT_COLOR

            pygame.draw.rect(panel_surface, fill_color, button_rect, border_radius=18)
            pygame.draw.rect(panel_surface, border_color, button_rect, width=3, border_radius=18)

            label_surface = self.menu_font.render(label, True, text_color)
            panel_surface.blit(label_surface, label_surface.get_rect(center=button_rect.center))

        self.screen.blit(panel_surface, panel_rect.topleft)

    def _draw_big_menu_grid(self, area: pygame.Rect) -> None:
        self._draw_snake_card(area)

    def _draw_snake_card(self, area: pygame.Rect) -> None:
        border_color = HEAD_HIGHLIGHT if self.menu_page_index == 0 else MENU_PANEL_BORDER
        pygame.draw.rect(self.screen, border_color, area, border_radius=26)
        inner = area.inflate(-10, -10)
        pygame.draw.rect(self.screen, (28, 32, 46), inner, border_radius=22)

        # Helper untuk menggambar ikon apel kecil
        def draw_apple_icon(surface, center, size):
            apple_color = FRUIT_COLOR
            stem_color = (90, 170, 110)
            radius = size // 2
            pygame.draw.circle(surface, apple_color, center, radius)
            stem_rect = pygame.Rect(center[0] - size // 8, center[1] - radius - size // 4, size // 4, size // 2)
            pygame.draw.rect(surface, stem_color, stem_rect, border_radius=2)

        # Helper untuk menggambar ikon rintangan kecil
        def draw_obstacle_icon(surface, center, size):
            rect = pygame.Rect(0, 0, size * 1.5, size * 0.4)
            rect.center = center
            pygame.draw.rect(surface, (230, 220, 255), rect, border_radius=3)
            pygame.draw.rect(surface, (255, 255, 255), rect.inflate(-4, -4), border_radius=2)

        captions = {
            "Makan apel untuk tumbuh!": draw_apple_icon,
            "Level Hard memiliki rintangan ekstra.": draw_obstacle_icon,
        }
        caption_font = self.small_font
        caption_top = inner.top + 20
        icon_size = caption_font.get_height()
        icon_padding = 8

        current_y = caption_top
        for line, icon_drawer in captions.items():
            text = caption_font.render(line, True, TEXT_COLOR)
            
            total_width = text.get_width() + icon_size + icon_padding
            start_x = inner.centerx - total_width // 2
            
            icon_center_y = current_y + icon_size // 2
            icon_drawer(self.screen, (start_x + icon_size // 2, icon_center_y), icon_size)
            
            text_x = start_x + icon_size + icon_padding
            text_y = current_y
            self.screen.blit(text, (text_x, text_y))
            
            current_y += caption_font.get_height() + 4

        preview_top = current_y + 10
        cta_height = 42
        cta_spacing = 18
        cta_top = inner.bottom - cta_height - cta_spacing
        cta = self.font.render("ENTER • Mulai", True, BACKGROUND)
        cta_rect = cta.get_rect()
        cta_bg = pygame.Rect(inner.left + 18, cta_top, inner.width - 36, cta_height)
        pygame.draw.rect(self.screen, FRUIT_COLOR, cta_bg, border_radius=16)
        self.screen.blit(
            cta,
            (cta_bg.left + (cta_bg.width - cta.get_width()) // 2, cta_bg.top + (cta_bg.height - cta.get_height()) // 2),
        )
        preview_bottom = cta_bg.top - cta_spacing
        preview_height = max(140, preview_bottom - preview_top)
        preview_area = pygame.Rect(inner.left + 12, preview_top, inner.width - 24, max(1, preview_height))
        preview_panel = pygame.Surface(preview_area.size, pygame.SRCALPHA)
        preview_panel.fill((16, 20, 32))
        pygame.draw.rect(preview_panel, MENU_PANEL_BORDER, preview_panel.get_rect(), width=2, border_radius=18)
        draw_menu_art(preview_panel, preview_panel.get_rect().inflate(-6, -6))
        _apply_round_mask(preview_panel)
        self.screen.blit(preview_panel, preview_area.topleft)

    def _menu_card_rect(self) -> pygame.Rect:
        width, height = self.screen.get_size()
        margin_x = max(60, width // 12)
        margin_y = max(60, height // 10)
        card_width = width - 2 * margin_x
        card_height = height - 2 * margin_y
        card_width = max(420, card_width)
        card_height = max(420, card_height)
        card_width = min(card_width, width - 40)
        card_height = min(card_height, height - 40)
        x = (width - card_width) // 2
        y = (height - card_height) // 2
        return pygame.Rect(x, y, card_width, card_height)

    def _draw_panel(self, card_rect: pygame.Rect, border_radius: int) -> pygame.Rect:
        shadow_pad = 28
        shadow_surface = pygame.Surface((card_rect.width + shadow_pad, card_rect.height + shadow_pad), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surface, (*MENU_SHADOW, 170), shadow_surface.get_rect(), border_radius=border_radius)
        self.screen.blit(shadow_surface, (card_rect.x - shadow_pad // 2, card_rect.y + shadow_pad // 2))

        pygame.draw.rect(self.screen, MENU_PANEL_BORDER, card_rect, border_radius=border_radius)
        inner_card = card_rect.inflate(-12, -12)
        pygame.draw.rect(self.screen, MENU_PANEL, inner_card, border_radius=max(22, border_radius - 6))
        return inner_card
    
    def _content_rect(self, panel_rect: pygame.Rect, padding: int) -> pygame.Rect:
        return panel_rect.inflate(-2 * padding, -2 * padding)

    def _ensure_assets_dir(self) -> None:
        os.makedirs(self.assets_dir, exist_ok=True)

    def _init_music(self) -> None:
        self._ensure_assets_dir()
        self.audio_manager.apply_music_for_state(self.state)

    def _write_wave(self, path: str, samples: array, sample_rate: int) -> None:
        with wave.open(path, "w") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(samples.tobytes())

    def _build_play_background(self) -> pygame.Surface:
        width, height = self.viewport_width, self.viewport_height
        surface = pygame.Surface((width, height))
        gradient_stops = [
            (0.0, (235, 240, 250)),
            (0.2, (160, 190, 240)),
            (0.55, (40, 70, 130)),
            (1.0, (5, 6, 12)),
        ]

        def lerp(first: Tuple[int, int, int], second: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
            return (
                int(first[0] + (second[0] - first[0]) * t),
                int(first[1] + (second[1] - first[1]) * t),
                int(first[2] + (second[2] - first[2]) * t),
            )

        for y in range(height):
            pos = y / max(1, height - 1)
            for idx in range(len(gradient_stops) - 1):
                start_pos, start_col = gradient_stops[idx]
                end_pos, end_col = gradient_stops[idx + 1]
                if start_pos <= pos <= end_pos:
                    local_t = 0 if end_pos == start_pos else (pos - start_pos) / (end_pos - start_pos)
                    color = lerp(start_col, end_col, local_t)
                    break
            else:
                color = gradient_stops[-1][1]
            pygame.draw.line(surface, color, (0, y), (width, y))

        haze = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.circle(haze, (255, 255, 255, 95), (width // 2, int(height * 0.18)), max(width // 3, 220))
        pygame.draw.circle(haze, (130, 190, 255, 70), (int(width * 0.25), int(height * 0.35)), max(width // 2, 260))
        pygame.draw.circle(haze, (90, 140, 220, 60), (int(width * 0.8), int(height * 0.32)), max(width // 2, 220))
        surface.blit(haze, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        horizon_y = int(height * 0.5)
        horizon = pygame.Surface((width, height), pygame.SRCALPHA)
        for idx in range(80):
            alpha = max(0, 80 - idx)
            pygame.draw.rect(
                horizon,
                (200, 220, 255, alpha),
                pygame.Rect(0, horizon_y - 40 + idx, width, 1),
            )
        surface.blit(horizon, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        rng = random.Random(2024)
        shimmer = pygame.Surface((width, height), pygame.SRCALPHA)
        for _ in range(260):
            x = rng.randint(0, width - 1)
            y = rng.randint(0, int(height * 0.6))
            radius = rng.randint(1, 2)
            alpha = rng.randint(40, 120)
            tint = rng.choice([(255, 255, 255), (200, 210, 255), (160, 200, 255)])
            pygame.draw.circle(shimmer, (*tint, alpha), (x, y), radius)
            if rng.random() < 0.12:
                pygame.draw.line(shimmer, (*tint, alpha), (x - 3, y), (x + 3, y))
        surface.blit(shimmer, (0, 0))

        fog = pygame.Surface((width, height), pygame.SRCALPHA)
        for y in range(height):
            depth = y / max(1, height - 1)
            alpha = int(50 * depth)
            color = (20, 26, 36, alpha)
            pygame.draw.line(fog, color, (0, y), (width, y))
        surface.blit(fog, (0, 0))

        return surface

    def draw_play_background(self) -> None:
        self.screen.blit(self.play_background, (0, 0))

    def draw_playfield(self) -> None:
        self.draw_play_background()
        self.draw_field_surface()
        self.draw_grid()
        self.draw_bonus()
        if self.current_level()[0] == "Hard":
            self.draw_obstacles()
        self.draw_food()
        self.draw_snake()
        self.draw_splashes()
        self.draw_score()
        self.draw_try_again_prompt()
        if self.state == GameState.PAUSED and not self.awaiting_restart:
            self.draw_pause_overlay()

    def draw_pause_overlay(self) -> None:
        width, height = self.screen.get_size()
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))

        pause_text = self.title_font.render("PAUSE", True, FRUIT_COLOR)
        pause_rect = pause_text.get_rect(center=(width // 2, height // 2 - 20))
        self.screen.blit(pause_text, pause_rect)

        instructions = [
            "Tekan SPASI untuk Lanjut",
            "Tekan O untuk Pengaturan",
            "Tekan M untuk Kembali ke Menu",
        ]
        for idx, line in enumerate(instructions):
            text = self.font.render(line, True, TEXT_COLOR)
            rect = text.get_rect(center=(width // 2, height // 2 + 60 + idx * 30))
            self.screen.blit(text, rect)

    def draw_try_again_prompt(self) -> None:
        if not self.awaiting_restart and self.try_again_timer <= 0:
            return
        panel_width = min(self.board_width - 80, 460)
        panel_height = 150
        fade = (
            1.0
            if self.awaiting_restart
            else self.try_again_timer / max(1, FRAMERATE * 3)
        )
        overlay_alpha = int(120 * fade)
        if overlay_alpha > 0:
            overlay = pygame.Surface((self.viewport_width, self.viewport_height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, overlay_alpha))
            self.screen.blit(overlay, (0, 0))

        panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        base_alpha = int(190 * min(1.0, fade + 0.2))
        panel_rect = panel_surface.get_rect()
        pygame.draw.rect(panel_surface, (8, 18, 32, base_alpha), panel_rect, border_radius=32)
        pygame.draw.rect(
            panel_surface,
            (120, 200, 255, min(220, base_alpha + 30)),
            panel_rect.inflate(-6, -6),
            width=2,
            border_radius=28,
        )
        main_text = self.alert_font.render("GAME OVER", True, HEAD_HIGHLIGHT)
        main_rect = main_text.get_rect(center=(panel_width // 2, panel_height // 2 - 35))
        panel_surface.blit(main_text, main_rect)

        message_lines = ["Tekan ENTER atau SPACE", "untuk mulai lagi"]
        line_gap = 0
        line_height = self.prompt_font.get_linesize()
        block_height = len(message_lines) * line_height + (len(message_lines) - 0) * line_gap
        block_top = main_rect.bottom + 0
        max_top = panel_height - block_height - 30
        if block_top > max_top:
            block_top = max_top
        min_top = main_rect.bottom + 4
        if block_top < min_top:
            block_top = min_top
        for idx, line in enumerate(message_lines):
            text_surface = self.prompt_font.render(line, True, TEXT_COLOR)
            center_y = block_top + idx * (line_height + line_gap) + line_height // 2
            text_rect = text_surface.get_rect(center=(panel_width // 2, center_y))
            panel_surface.blit(text_surface, text_rect)

        shadow_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surface, (0, 0, 0, int(base_alpha * 0.6)), panel_rect, border_radius=32)
        center_point = self.board_rect.center
        target_rect = panel_surface.get_rect(center=center_point)
        self.screen.blit(shadow_surface, target_rect.move(4, 8))
        self.screen.blit(panel_surface, target_rect)

    def spawn_splash(self, head_position: Tuple[int, int], direction: Direction) -> None:
        center = self._board_to_screen(
            (head_position[0] + GRID_SIZE / 2, head_position[1] + GRID_SIZE / 2)
        )
        dir_x, dir_y = direction.vector
        for _ in range(14):
            thrust = random.uniform(2.0, 5.0)
            spread_x = random.uniform(-2.0, 2.0)
            spread_y = random.uniform(-1.5, 1.5)
            velocity = [
                dir_x * thrust + spread_x,
                dir_y * thrust + spread_y - 1.0,
            ]
            lifetime = int(FRAMERATE * 0.8)
            self.splashes.append(
                {
                    "pos": [center[0], center[1]],
                    "vel": velocity,
                    "life": lifetime,
                    "max_life": lifetime,
                }
            )

    def update_splashes(self) -> None:
        survivors: List[dict] = []
        for droplet in self.splashes:
            droplet["vel"][1] += 0.25
            droplet["pos"][0] += droplet["vel"][0]
            droplet["pos"][1] += droplet["vel"][1]
            droplet["life"] -= 1
            if droplet["life"] > 0:
                survivors.append(droplet)
        self.splashes = survivors

    def update_bonus(self) -> None:
        if self.bonus:
            self.bonus["life"] -= 1
            if self.bonus["life"] <= 0:
                self.bonus = None
                self.bonus_progress = 0
        if self.active_bonus_timer > 0:
            self.active_bonus_timer -= 1
            if self.active_bonus_timer <= 0:
                self.active_bonus_message = ""

    def draw_splashes(self) -> None:
        for droplet in self.splashes:
            ratio = droplet["life"] / droplet["max_life"]
            radius = max(1, int(4 * ratio))
            pos = (int(droplet["pos"][0]), int(droplet["pos"][1]))
            pygame.draw.circle(self.screen, SPLASH_COLOR, pos, radius)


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


def _apply_round_mask(surface: pygame.Surface, radius: int = 18) -> None:
    mask = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
    surface.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    clock = pygame.time.Clock()
    game = SnakeGame(screen, clock)
    game.run()


if __name__ == "__main__":
    main()
