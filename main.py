"""Polished, high-FPS Pygame interface for 2048byradical with silky animations."""

from __future__ import annotations

from dataclasses import dataclass
import math
import sys
from typing import Optional

import pygame

from game_logic import BestScoreStore, Direction, Game2048, GameSettings, MoveResult


# ---------------------------------------------------------------------------
# Easing helpers
# ---------------------------------------------------------------------------

def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def pop_scale_curve(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 + 0.16 * math.sin(math.pi * t)


# ---------------------------------------------------------------------------
# Themes
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Theme:
    name: str
    bg: tuple[int, int, int]
    card_bg: tuple[int, int, int]
    card_border: tuple[int, int, int]
    board_bg: tuple[int, int, int]
    board_shadow: tuple[int, int, int, int]
    empty_cell: tuple[int, int, int]
    text_primary: tuple[int, int, int]
    text_secondary: tuple[int, int, int]
    btn_bg: tuple[int, int, int]
    btn_hover: tuple[int, int, int]
    btn_text: tuple[int, int, int]
    btn_disabled_bg: tuple[int, int, int]
    btn_disabled_text: tuple[int, int, int]
    accent: tuple[int, int, int]
    accent_hover: tuple[int, int, int]
    accent_text: tuple[int, int, int]
    overlay_bg: tuple[int, int, int, int]
    modal_bg: tuple[int, int, int]
    toggle_off: tuple[int, int, int]
    toggle_on: tuple[int, int, int]
    warn_color: tuple[int, int, int]
    danger_color: tuple[int, int, int]
    tile_colors: dict[int, tuple[tuple[int, int, int], tuple[int, int, int]]]
    tile_super: tuple[tuple[int, int, int], tuple[int, int, int]]


LIGHT_THEME = Theme(
    name="light",
    bg=(250, 248, 239),
    card_bg=(238, 228, 218),
    card_border=(220, 208, 195),
    board_bg=(187, 173, 160),
    board_shadow=(120, 106, 94, 42),
    empty_cell=(205, 193, 180),
    text_primary=(119, 110, 101),
    text_secondary=(148, 138, 127),
    btn_bg=(143, 122, 102),
    btn_hover=(162, 140, 118),
    btn_text=(249, 246, 242),
    btn_disabled_bg=(214, 205, 196),
    btn_disabled_text=(168, 158, 148),
    accent=(237, 194, 46),
    accent_hover=(243, 206, 74),
    accent_text=(255, 255, 255),
    overlay_bg=(250, 248, 239, 212),
    modal_bg=(255, 253, 247),
    toggle_off=(196, 185, 174),
    toggle_on=(106, 168, 118),
    warn_color=(217, 130, 43),
    danger_color=(209, 73, 73),
    tile_colors={
        2: ((238, 228, 218), (119, 110, 101)),
        4: ((237, 224, 200), (119, 110, 101)),
        8: ((242, 177, 121), (249, 246, 242)),
        16: ((245, 149, 99), (249, 246, 242)),
        32: ((246, 124, 95), (249, 246, 242)),
        64: ((246, 94, 59), (249, 246, 242)),
        128: ((237, 207, 114), (249, 246, 242)),
        256: ((237, 204, 97), (249, 246, 242)),
        512: ((237, 200, 80), (249, 246, 242)),
        1024: ((237, 197, 63), (249, 246, 242)),
        2048: ((237, 194, 46), (255, 255, 255)),
    },
    tile_super=((60, 58, 50), (249, 246, 242)),
)

DARK_THEME = Theme(
    name="dark",
    bg=(18, 22, 31),
    card_bg=(30, 36, 49),
    card_border=(48, 57, 76),
    board_bg=(28, 34, 46),
    board_shadow=(0, 0, 0, 95),
    empty_cell=(43, 51, 68),
    text_primary=(236, 240, 248),
    text_secondary=(149, 161, 184),
    btn_bg=(50, 60, 80),
    btn_hover=(66, 79, 105),
    btn_text=(238, 242, 250),
    btn_disabled_bg=(34, 41, 54),
    btn_disabled_text=(92, 103, 124),
    accent=(245, 183, 49),
    accent_hover=(252, 198, 78),
    accent_text=(24, 24, 28),
    overlay_bg=(16, 20, 29, 218),
    modal_bg=(28, 34, 46),
    toggle_off=(64, 75, 97),
    toggle_on=(72, 187, 120),
    warn_color=(246, 173, 85),
    danger_color=(245, 101, 101),
    tile_colors={
        2: ((52, 62, 82), (232, 238, 248)),
        4: ((66, 79, 104), (240, 244, 252)),
        8: ((227, 134, 68), (255, 255, 255)),
        16: ((232, 106, 62), (255, 255, 255)),
        32: ((229, 77, 77), (255, 255, 255)),
        64: ((214, 52, 88), (255, 255, 255)),
        128: ((147, 99, 224), (255, 255, 255)),
        256: ((122, 86, 229), (255, 255, 255)),
        512: ((73, 131, 232), (255, 255, 255)),
        1024: ((45, 172, 196), (255, 255, 255)),
        2048: ((245, 183, 49), (24, 24, 28)),
    },
    tile_super=((255, 105, 180), (255, 255, 255)),
)


# ---------------------------------------------------------------------------
# Font & Supersampled Surface Cache
# ---------------------------------------------------------------------------

class FontManager:
    """Resolve Korean-capable system fonts and cache sized instances."""

    def __init__(self) -> None:
        self._font_path = self._find_font_path()
        self._cache: dict[tuple[int, bool], pygame.font.Font] = {}

    @staticmethod
    def _find_font_path() -> Optional[str]:
        candidates = (
            "applesdgothicneo",
            "nanumgothic",
            "malgungothic",
            "notosanscjk",
            "notosans",
            "arial",
        )
        for name in candidates:
            path = pygame.font.match_font(name)
            if path:
                return path
        return None

    def get(self, size: int, bold: bool = False) -> pygame.font.Font:
        size = max(10, int(size))
        key = (size, bold)
        font = self._cache.get(key)
        if font is None:
            if self._font_path:
                font = pygame.font.Font(self._font_path, size)
                font.set_bold(bold)
            else:
                font = pygame.font.SysFont("sans", size, bold=bold)
            self._cache[key] = font
        return font


class SurfaceCache:
    """Caches 2x-supersampled anti-aliased rounded rects and tile faces."""

    def __init__(self, fonts: FontManager) -> None:
        self.fonts = fonts
        self._rect_cache: dict[tuple, pygame.Surface] = {}
        self._tile_cache: dict[tuple, pygame.Surface] = {}

    def clear(self) -> None:
        self._rect_cache.clear()
        self._tile_cache.clear()

    def rounded_rect(
        self,
        width: int,
        height: int,
        radius: int,
        color: tuple[int, ...],
        border_color: Optional[tuple[int, int, int]] = None,
        border_width: int = 0,
    ) -> pygame.Surface:
        width = max(2, int(width))
        height = max(2, int(height))
        radius = max(0, min(int(radius), min(width, height) // 2))
        key = (width, height, radius, color, border_color, border_width)
        cached = self._rect_cache.get(key)
        if cached is not None:
            return cached

        scale = 2
        hi = pygame.Surface((width * scale, height * scale), pygame.SRCALPHA)
        pygame.draw.rect(
            hi,
            color,
            (0, 0, width * scale, height * scale),
            border_radius=radius * scale,
        )
        if border_color and border_width > 0:
            pygame.draw.rect(
                hi,
                border_color,
                (0, 0, width * scale, height * scale),
                width=border_width * scale,
                border_radius=radius * scale,
            )
        surf = pygame.transform.smoothscale(hi, (width, height))
        if len(self._rect_cache) > 400:
            self._rect_cache.clear()
        self._rect_cache[key] = surf
        return surf

    def tile_surface(
        self,
        theme: Theme,
        value: int,
        tile_size: int,
        radius: int,
        scale_factor: float = 1.0,
    ) -> pygame.Surface:
        draw_size = max(4, int(round(tile_size * scale_factor)))
        key = (theme.name, value, draw_size, radius)
        cached = self._tile_cache.get(key)
        if cached is not None:
            return cached

        bg_color, fg_color = theme.tile_colors.get(value, theme.tile_super)
        ss = 2
        hi_size = draw_size * ss
        hi_radius = min(hi_size // 2, max(2, int(round(radius * scale_factor * ss))))
        hi = pygame.Surface((hi_size, hi_size), pygame.SRCALPHA)

        # Top subtle bevel highlight for tactile depth (fully opaque to avoid alpha seams)
        highlight_color = tuple(min(255, c + 16) for c in bg_color)
        pygame.draw.rect(hi, highlight_color, (0, 0, hi_size, hi_size), border_radius=hi_radius)
        pygame.draw.rect(hi, bg_color, (0, 4, hi_size, hi_size - 4), border_radius=hi_radius)

        if value >= 2048:
            border_col = (255, 240, 165) if theme.name == "light" else (255, 215, 100)
            pygame.draw.rect(
                hi,
                border_col,
                (2, 2, hi_size - 4, hi_size - 4),
                width=4,
                border_radius=max(2, hi_radius - 2),
            )

        label = str(value)
        digits = len(label)
        if digits <= 2:
            font_ratio = 0.44
        elif digits == 3:
            font_ratio = 0.36
        elif digits == 4:
            font_ratio = 0.29
        else:
            font_ratio = 0.23

        font = self.fonts.get(max(12, int(hi_size * font_ratio)), bold=True)
        txt_surf = font.render(label, True, fg_color)
        txt_rect = txt_surf.get_rect(center=(hi_size // 2, hi_size // 2))
        hi.blit(txt_surf, txt_rect)

        surf = pygame.transform.smoothscale(hi, (draw_size, draw_size))
        if len(self._tile_cache) > 500:
            self._tile_cache.clear()
        self._tile_cache[key] = surf
        return surf


# ---------------------------------------------------------------------------
# Animation Data Structures
# ---------------------------------------------------------------------------

@dataclass
class FloatingText:
    text: str
    x: float
    y: float
    color: tuple[int, int, int]
    font_size: int
    elapsed: float = 0.0
    duration: float = 0.65


@dataclass
class ActiveMoveAnim:
    result: MoveResult
    elapsed: float = 0.0
    slide_duration: float = 0.115
    pop_duration: float = 0.145

    @property
    def in_slide(self) -> bool:
        return self.elapsed < self.slide_duration

    @property
    def done(self) -> bool:
        return self.elapsed >= self.slide_duration + self.pop_duration

    @property
    def slide_progress(self) -> float:
        return min(1.0, self.elapsed / self.slide_duration)

    @property
    def pop_progress(self) -> float:
        if self.elapsed <= self.slide_duration:
            return 0.0
        return min(1.0, (self.elapsed - self.slide_duration) / self.pop_duration)


@dataclass
class SpawnOnlyAnim:
    positions: list[tuple[int, int]]
    elapsed: float = 0.0
    duration: float = 0.18

    @property
    def done(self) -> bool:
        return self.elapsed >= self.duration


@dataclass
class BumpAnim:
    direction: Direction
    elapsed: float = 0.0
    duration: float = 0.10

    @property
    def done(self) -> bool:
        return self.elapsed >= self.duration

    def offset(self) -> tuple[float, float]:
        if self.done:
            return (0.0, 0.0)
        t = self.elapsed / self.duration
        mag = 5.0 * math.sin(math.pi * t)
        if self.direction == Direction.LEFT:
            return (-mag, 0.0)
        if self.direction == Direction.RIGHT:
            return (mag, 0.0)
        if self.direction == Direction.UP:
            return (0.0, -mag)
        return (0.0, mag)


# ---------------------------------------------------------------------------
# UI Button & Layout
# ---------------------------------------------------------------------------

@dataclass
class ButtonRect:
    action: str
    rect: pygame.Rect
    label: str
    enabled: bool = True
    primary: bool = False


@dataclass
class Layout:
    width: int
    height: int
    pad_x: int
    header_rect: pygame.Rect
    logo_rect: pygame.Rect
    score_rect: pygame.Rect
    best_rect: pygame.Rect
    toolbar_rect: pygame.Rect
    board_rect: pygame.Rect
    footer_rect: pygame.Rect
    cell_size: float
    gap: float
    board_pad: float
    tile_radius: int


# ---------------------------------------------------------------------------
# Pygame Application
# ---------------------------------------------------------------------------

class GameApp:
    """Interactive Pygame application for 2048byradical."""

    DEFAULT_W = 540
    DEFAULT_H = 720
    MIN_W = 440
    MIN_H = 600
    FPS = 120

    def __init__(
        self,
        headless: bool = False,
        score_store: Optional[BestScoreStore] = None,
    ) -> None:
        pygame.init()
        pygame.display.set_caption("2048 by Radical")
        flags = pygame.RESIZABLE | pygame.DOUBLEBUF
        if headless:
            flags = 0
        self.screen = pygame.display.set_mode((self.DEFAULT_W, self.DEFAULT_H), flags)
        self.clock = pygame.time.Clock()

        self.fonts = FontManager()
        self.surfaces = SurfaceCache(self.fonts)
        self.theme: Theme = LIGHT_THEME

        self.game = Game2048(GameSettings(grid_size=4), score_store=score_store)
        self.displayed_score: float = 0.0
        self.displayed_best: float = float(self.game.best_score)

        # Animations
        self.move_anim: Optional[ActiveMoveAnim] = None
        self.initial_anim: Optional[SpawnOnlyAnim] = SpawnOnlyAnim(
            positions=[ev.pos for ev in self.game.initial_spawns]
        )
        self.bump_anim: Optional[BumpAnim] = None
        self.floating_texts: list[FloatingText] = []
        self.overlay_alpha: float = 0.0

        # UI state
        self.settings_open: bool = False
        self.modal_alpha: float = 0.0
        self.draft_settings: GameSettings = GameSettings(**self.game.settings.__dict__)
        self.toggle_anims: dict[str, float] = {
            "turn_score_bonus": float(self.draft_settings.turn_score_bonus),
            "no_merge_limit": float(self.draft_settings.no_merge_limit),
            "random_power_spawn": float(self.draft_settings.random_power_spawn),
        }

        self.buttons: list[ButtonRect] = []
        self.modal_buttons: list[ButtonRect] = []
        self.drag_start: Optional[tuple[int, int]] = None
        self.drag_consumed: bool = False
        self.running: bool = True

        self.layout = self._compute_layout(self.DEFAULT_W, self.DEFAULT_H)

    def _compute_layout(self, width: int, height: int) -> Layout:
        width = max(self.MIN_W, width)
        height = max(self.MIN_H, height)
        pad_x = max(20, int(width * 0.055))
        content_w = width - 2 * pad_x

        # Vertical proportions
        top_y = max(18, int(height * 0.032))
        header_h = 84
        header_rect = pygame.Rect(pad_x, top_y, content_w, header_h)

        logo_rect = pygame.Rect(pad_x, top_y, 118, header_h)
        card_w = min(132, max(96, (content_w - 134) // 2))
        card_gap = 10
        best_rect = pygame.Rect(header_rect.right - card_w, top_y, card_w, 64)
        score_rect = pygame.Rect(best_rect.left - card_gap - card_w, top_y, card_w, 64)

        toolbar_y = header_rect.bottom + 12
        toolbar_h = 40
        toolbar_rect = pygame.Rect(pad_x, toolbar_y, content_w, toolbar_h)

        footer_h = 34
        avail_board_h = height - (toolbar_rect.bottom + 18) - footer_h - 16
        board_side = max(240, min(content_w, avail_board_h))
        board_x = (width - board_side) // 2
        board_y = toolbar_rect.bottom + 14 + max(0, (avail_board_h - board_side) // 2)
        board_rect = pygame.Rect(board_x, board_y, board_side, board_side)
        footer_rect = pygame.Rect(board_x, board_rect.bottom + 10, board_side, footer_h)

        n = self.game.settings.grid_size
        board_pad = max(8.0, board_side * 0.026)
        gap = max(5.0, board_side * (0.024 if n <= 5 else 0.017))
        cell_size = (board_side - 2 * board_pad - (n - 1) * gap) / n
        tile_radius = max(5, int(cell_size * 0.12))

        return Layout(
            width=width,
            height=height,
            pad_x=pad_x,
            header_rect=header_rect,
            logo_rect=logo_rect,
            score_rect=score_rect,
            best_rect=best_rect,
            toolbar_rect=toolbar_rect,
            board_rect=board_rect,
            footer_rect=footer_rect,
            cell_size=cell_size,
            gap=gap,
            board_pad=board_pad,
            tile_radius=tile_radius,
        )

    def _cell_rect(self, row: int, col: int, shake: tuple[float, float] = (0.0, 0.0)) -> pygame.Rect:
        L = self.layout
        x = L.board_rect.x + L.board_pad + col * (L.cell_size + L.gap) + shake[0]
        y = L.board_rect.y + L.board_pad + row * (L.cell_size + L.gap) + shake[1]
        return pygame.Rect(int(round(x)), int(round(y)), int(round(L.cell_size)), int(round(L.cell_size)))

    def _cell_center(self, row: int, col: int) -> tuple[float, float]:
        r = self._cell_rect(row, col)
        return float(r.centerx), float(r.centery)

    # -----------------------------------------------------------------------
    # Game Actions
    # -----------------------------------------------------------------------

    def _finish_active_animations(self) -> None:
        self.move_anim = None
        self.initial_anim = None

    def trigger_move(self, direction: Direction) -> None:
        if self.settings_open:
            return
        if self.game.game_over or (self.game.won and not self.game.keep_playing):
            return

        # Instant snap for rapid successive inputs so players never feel input lag
        self._finish_active_animations()

        result = self.game.move(direction)
        if not result.changed:
            self.bump_anim = BumpAnim(direction=direction)
            return

        self.move_anim = ActiveMoveAnim(result=result)

        if result.score_gained > 0:
            self.floating_texts.append(
                FloatingText(
                    text=f"+{result.score_gained}",
                    x=float(self.layout.score_rect.centerx),
                    y=float(self.layout.score_rect.top + 10),
                    color=self.theme.accent if self.theme.name == "dark" else (180, 125, 30),
                    font_size=20,
                )
            )
            for merge in result.merges:
                cx, cy = self._cell_center(merge.pos[0], merge.pos[1])
                self.floating_texts.append(
                    FloatingText(
                        text=f"+{merge.value}",
                        x=cx,
                        y=cy - self.layout.cell_size * 0.25,
                        color=(255, 250, 220),
                        font_size=max(14, int(self.layout.cell_size * 0.22)),
                        duration=0.52,
                    )
                )

    def trigger_undo(self) -> None:
        if self.settings_open:
            return
        self._finish_active_animations()
        if self.game.undo():
            self.overlay_alpha = 0.0

    def trigger_reset(self, new_settings: Optional[GameSettings] = None) -> None:
        self._finish_active_animations()
        self.bump_anim = None
        self.floating_texts.clear()
        self.overlay_alpha = 0.0
        self.game.reset(new_settings)
        self.layout = self._compute_layout(*self.screen.get_size())
        self.surfaces.clear()
        self.displayed_score = 0.0
        self.displayed_best = float(self.game.best_score)
        self.initial_anim = SpawnOnlyAnim(
            positions=[ev.pos for ev in self.game.initial_spawns]
        )

    def toggle_theme(self) -> None:
        self.theme = DARK_THEME if self.theme.name == "light" else LIGHT_THEME
        self.surfaces.clear()

    def open_settings(self) -> None:
        self.draft_settings = GameSettings(**self.game.settings.__dict__)
        self.settings_open = True

    def apply_settings(self) -> None:
        size_changed = self.draft_settings.grid_size != self.game.settings.grid_size
        self.settings_open = False
        if size_changed:
            self.trigger_reset(GameSettings(**self.draft_settings.__dict__))
        else:
            self.game.settings.turn_score_bonus = self.draft_settings.turn_score_bonus
            self.game.settings.no_merge_limit = self.draft_settings.no_merge_limit
            self.game.settings.random_power_spawn = self.draft_settings.random_power_spawn
            if not self.game.settings.no_merge_limit:
                self.game.no_merge_streak = 0

    # -----------------------------------------------------------------------
    # Event & Update Loop
    # -----------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.VIDEORESIZE:
            w = max(self.MIN_W, event.w)
            h = max(self.MIN_H, event.h)
            self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE | pygame.DOUBLEBUF)
            self.layout = self._compute_layout(w, h)
            self.surfaces.clear()
            return

        if event.type == pygame.KEYDOWN:
            self._handle_keydown(event)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_down(event.pos)
            return

        if event.type == pygame.MOUSEMOTION:
            if self.drag_start is not None and not self.drag_consumed and not self.settings_open:
                dx = event.pos[0] - self.drag_start[0]
                dy = event.pos[1] - self.drag_start[1]
                if math.hypot(dx, dy) >= 28:
                    self.drag_consumed = True
                    if abs(dx) >= abs(dy):
                        self.trigger_move(Direction.RIGHT if dx > 0 else Direction.LEFT)
                    else:
                        self.trigger_move(Direction.DOWN if dy > 0 else Direction.UP)
            return

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.drag_start = None
            self.drag_consumed = False

    def _handle_keydown(self, event: pygame.event.Event) -> None:
        key = event.key
        if self.settings_open:
            if key in (pygame.K_ESCAPE, pygame.K_s):
                self.settings_open = False
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.apply_settings()
            return

        dir_map = {
            pygame.K_LEFT: Direction.LEFT,
            pygame.K_a: Direction.LEFT,
            pygame.K_RIGHT: Direction.RIGHT,
            pygame.K_d: Direction.RIGHT,
            pygame.K_UP: Direction.UP,
            pygame.K_w: Direction.UP,
            pygame.K_DOWN: Direction.DOWN,
            pygame.K_s: Direction.DOWN,
        }
        if key in dir_map:
            self.trigger_move(dir_map[key])
        elif key == pygame.K_z:
            self.trigger_undo()
        elif key == pygame.K_r:
            self.trigger_reset()
        elif key == pygame.K_t:
            self.toggle_theme()
        elif key == pygame.K_ESCAPE and self.game.won and not self.game.keep_playing:
            self.game.continue_after_win()

    def _handle_mouse_down(self, pos: tuple[int, int]) -> None:
        if self.settings_open:
            for btn in self.modal_buttons:
                if btn.enabled and btn.rect.collidepoint(pos):
                    self._dispatch_action(btn.action)
                    return
            # Click outside modal card closes it
            card = self._modal_card_rect()
            if not card.collidepoint(pos):
                self.settings_open = False
            return

        for btn in self.buttons:
            if btn.enabled and btn.rect.collidepoint(pos):
                self._dispatch_action(btn.action)
                return

        if self.layout.board_rect.collidepoint(pos):
            self.drag_start = pos
            self.drag_consumed = False

    def _dispatch_action(self, action: str) -> None:
        if action == "new_game":
            self.trigger_reset()
        elif action == "undo":
            self.trigger_undo()
        elif action == "theme":
            self.toggle_theme()
        elif action == "settings":
            self.open_settings()
        elif action == "continue":
            self.game.continue_after_win()
            self.overlay_alpha = 0.0
        elif action == "close_modal":
            self.settings_open = False
        elif action == "apply_modal":
            self.apply_settings()
        elif action == "toggle_turn_bonus":
            self.draft_settings.turn_score_bonus = not self.draft_settings.turn_score_bonus
        elif action == "toggle_no_merge":
            self.draft_settings.no_merge_limit = not self.draft_settings.no_merge_limit
        elif action == "toggle_random_spawn":
            self.draft_settings.random_power_spawn = not self.draft_settings.random_power_spawn
        elif action.startswith("size_"):
            self.draft_settings.grid_size = int(action.split("_")[1])
        elif action == "cycle_size":
            next_n = self.game.settings.grid_size + 1
            if next_n > 8:
                next_n = 3
            s = GameSettings(**self.game.settings.__dict__)
            s.grid_size = next_n
            self.trigger_reset(s)

    def update(self, dt: float) -> None:
        # Smooth score counters
        rate = 1.0 - math.exp(-18.0 * dt)
        self.displayed_score += (self.game.effective_score - self.displayed_score) * rate
        self.displayed_best += (self.game.best_score - self.displayed_best) * rate

        if self.move_anim is not None:
            self.move_anim.elapsed += dt
            if self.move_anim.done:
                self.move_anim = None

        if self.initial_anim is not None:
            self.initial_anim.elapsed += dt
            if self.initial_anim.done:
                self.initial_anim = None

        if self.bump_anim is not None:
            self.bump_anim.elapsed += dt
            if self.bump_anim.done:
                self.bump_anim = None

        for ft in self.floating_texts:
            ft.elapsed += dt
            ft.y -= 36.0 * dt
        self.floating_texts = [ft for ft in self.floating_texts if ft.elapsed < ft.duration]

        show_overlay = self.game.game_over or (self.game.won and not self.game.keep_playing)
        target_overlay = 1.0 if (show_overlay and self.move_anim is None) else 0.0
        self.overlay_alpha += (target_overlay - self.overlay_alpha) * min(1.0, 10.0 * dt)

        target_modal = 1.0 if self.settings_open else 0.0
        self.modal_alpha += (target_modal - self.modal_alpha) * min(1.0, 14.0 * dt)

        # Toggle switch thumb smoothing
        for attr in ("turn_score_bonus", "no_merge_limit", "random_power_spawn"):
            target = 1.0 if getattr(self.draft_settings, attr) else 0.0
            self.toggle_anims[attr] += (target - self.toggle_anims[attr]) * min(1.0, 16.0 * dt)

    # -----------------------------------------------------------------------
    # Rendering
    # -----------------------------------------------------------------------

    def _draw_button(
        self,
        btn: ButtonRect,
        mouse_pos: tuple[int, int],
        font_size: int = 14,
        radius: int = 10,
    ) -> None:
        t = self.theme
        hovered = btn.enabled and btn.rect.collidepoint(mouse_pos)
        if not btn.enabled:
            bg = t.btn_disabled_bg
            fg = t.btn_disabled_text
        elif btn.primary:
            bg = t.accent_hover if hovered else t.accent
            fg = t.accent_text
        else:
            bg = t.btn_hover if hovered else t.btn_bg
            fg = t.btn_text

        surf = self.surfaces.rounded_rect(btn.rect.width, btn.rect.height, radius, bg)
        self.screen.blit(surf, btn.rect.topleft)

        font = self.fonts.get(font_size, bold=True)
        txt = font.render(btn.label, True, fg)
        self.screen.blit(txt, txt.get_rect(center=btn.rect.center))

    def _draw_header(self) -> None:
        L = self.layout
        t = self.theme

        # 2048 Emblem Tile
        logo_bg, logo_fg = t.tile_colors[2048]
        logo_surf = self.surfaces.rounded_rect(L.logo_rect.width, L.logo_rect.height, 14, logo_bg)
        self.screen.blit(logo_surf, L.logo_rect.topleft)

        f_title = self.fonts.get(34, bold=True)
        txt_title = f_title.render("2048", True, logo_fg)
        self.screen.blit(txt_title, txt_title.get_rect(center=(L.logo_rect.centerx, L.logo_rect.centery - 9)))

        f_sub = self.fonts.get(11, bold=True)
        txt_sub = f_sub.render("BY RADICAL", True, logo_fg)
        self.screen.blit(txt_sub, txt_sub.get_rect(center=(L.logo_rect.centerx, L.logo_rect.centery + 20)))

        # Score & Best Score Cards
        for rect, label, val in (
            (L.score_rect, "점수", int(round(self.displayed_score))),
            (L.best_rect, "최고 점수", int(round(self.displayed_best))),
        ):
            card = self.surfaces.rounded_rect(
                rect.width, rect.height, 12, t.card_bg, t.card_border, 1
            )
            self.screen.blit(card, rect.topleft)

            f_lbl = self.fonts.get(12, bold=True)
            f_val = self.fonts.get(22 if len(str(val)) <= 5 else 18, bold=True)
            lbl_s = f_lbl.render(label, True, t.text_secondary)
            val_s = f_val.render(f"{val:,}", True, t.text_primary)
            self.screen.blit(lbl_s, lbl_s.get_rect(center=(rect.centerx, rect.top + 18)))
            self.screen.blit(val_s, val_s.get_rect(center=(rect.centerx, rect.top + 43)))

        # Active rule pills next to logo
        badges = []
        if self.game.settings.turn_score_bonus:
            badges.append("턴보너스")
        if self.game.settings.no_merge_limit:
            badges.append("3턴제한")
        if self.game.settings.random_power_spawn:
            badges.append("랜덤스폰")

        if badges:
            bx = L.logo_rect.right + 12
            by = L.score_rect.bottom + 5
            f_badge = self.fonts.get(11, bold=True)
            for b in badges:
                txt = f_badge.render(b, True, t.text_primary)
                pw = txt.get_width() + 14
                if bx + pw > L.header_rect.right:
                    break
                pill = self.surfaces.rounded_rect(pw, 19, 8, t.card_bg)
                self.screen.blit(pill, (bx, by))
                self.screen.blit(txt, txt.get_rect(center=(bx + pw // 2, by + 9)))
                bx += pw + 6

    def _draw_toolbar(self, mouse_pos: tuple[int, int]) -> None:
        L = self.layout
        self.buttons.clear()
        specs = [
            ("new_game", "새 게임", True, False),
            ("undo", "되돌리기", self.game.can_undo, False),
            ("cycle_size", f"{self.game.settings.grid_size}x{self.game.settings.grid_size}", True, False),
            ("settings", "설정", True, False),
            ("theme", "다크" if self.theme.name == "light" else "라이트", True, False),
        ]
        gap = 8
        count = len(specs)
        btn_w = (L.toolbar_rect.width - gap * (count - 1)) / count
        for idx, (action, label, enabled, primary) in enumerate(specs):
            x = int(round(L.toolbar_rect.x + idx * (btn_w + gap)))
            w = int(round(btn_w))
            rect = pygame.Rect(x, L.toolbar_rect.y, w, L.toolbar_rect.height)
            btn = ButtonRect(action=action, rect=rect, label=label, enabled=enabled, primary=primary)
            self.buttons.append(btn)
            self._draw_button(btn, mouse_pos, font_size=13, radius=10)

    def _draw_tile_at(self, value: int, center_x: float, center_y: float, scale: float = 1.0, alpha: int = 255) -> None:
        if value <= 0 or scale <= 0.02:
            return
        L = self.layout
        tile_px = int(round(L.cell_size))
        surf = self.surfaces.tile_surface(self.theme, value, tile_px, L.tile_radius, scale_factor=scale)
        if alpha < 255:
            surf = surf.copy()
            surf.set_alpha(max(0, min(255, alpha)))
        rect = surf.get_rect(center=(int(round(center_x)), int(round(center_y))))
        self.screen.blit(surf, rect)

    def _draw_board(self) -> None:
        L = self.layout
        t = self.theme
        shake = self.bump_anim.offset() if self.bump_anim is not None else (0.0, 0.0)

        bx = int(round(L.board_rect.x + shake[0]))
        by = int(round(L.board_rect.y + shake[1]))

        # Soft board drop shadow
        shadow = self.surfaces.rounded_rect(L.board_rect.width, L.board_rect.height, 18, t.board_shadow)
        self.screen.blit(shadow, (bx, by + 6))

        # Board background
        board_surf = self.surfaces.rounded_rect(L.board_rect.width, L.board_rect.height, 16, t.board_bg)
        self.screen.blit(board_surf, (bx, by))

        # Empty grid slots
        n = self.game.settings.grid_size
        slot_px = int(round(L.cell_size))
        empty_surf = self.surfaces.rounded_rect(slot_px, slot_px, L.tile_radius, t.empty_cell)
        for r in range(n):
            for c in range(n):
                cr = self._cell_rect(r, c, shake)
                self.screen.blit(empty_surf, cr.topleft)

        # Render tiles according to active animation phase
        if self.move_anim is not None and self.move_anim.in_slide:
            p = ease_out_cubic(self.move_anim.slide_progress)
            for mv in self.move_anim.result.moves:
                sx, sy = self._cell_center(*mv.from_pos)
                ex, ey = self._cell_center(*mv.to_pos)
                cx = sx + (ex - sx) * p + shake[0]
                cy = sy + (ey - sy) * p + shake[1]
                self._draw_tile_at(mv.value, cx, cy)
            return

        merged_set: set[tuple[int, int]] = set()
        spawned_pos: Optional[tuple[int, int]] = None
        pop_p = 1.0
        if self.move_anim is not None:
            pop_p = self.move_anim.pop_progress
            merged_set = {m.pos for m in self.move_anim.result.merges}
            if self.move_anim.result.spawned is not None:
                spawned_pos = self.move_anim.result.spawned.pos

        init_set: set[tuple[int, int]] = set()
        init_p = 1.0
        if self.initial_anim is not None:
            init_set = set(self.initial_anim.positions)
            init_p = min(1.0, self.initial_anim.elapsed / self.initial_anim.duration)

        for r in range(n):
            for c in range(n):
                val = self.game.board[r][c]
                if val == 0:
                    continue
                cr = self._cell_rect(r, c, shake)
                if (r, c) in merged_set:
                    scale = pop_scale_curve(pop_p)
                    self._draw_tile_at(val, float(cr.centerx), float(cr.centery), scale=scale)
                elif (r, c) == spawned_pos:
                    scale = max(0.15, ease_out_back(pop_p))
                    alpha = int(255 * min(1.0, pop_p * 1.4))
                    self._draw_tile_at(val, float(cr.centerx), float(cr.centery), scale=scale, alpha=alpha)
                elif (r, c) in init_set:
                    scale = max(0.15, ease_out_back(init_p))
                    alpha = int(255 * min(1.0, init_p * 1.4))
                    self._draw_tile_at(val, float(cr.centerx), float(cr.centery), scale=scale, alpha=alpha)
                else:
                    self._draw_tile_at(val, float(cr.centerx), float(cr.centery))

    def _draw_footer(self) -> None:
        L = self.layout
        t = self.theme
        f = self.fonts.get(13, bold=True)

        left_text = f"턴 {self.game.turn}  ·  최대 타일 {self.game.max_tile}"
        left_s = f.render(left_text, True, t.text_secondary)
        self.screen.blit(left_s, (L.footer_rect.x, L.footer_rect.y + 4))

        if self.game.settings.no_merge_limit:
            streak = self.game.no_merge_streak
            col = t.danger_color if streak >= 2 else (t.warn_color if streak == 1 else t.text_secondary)
            right_text = f"미병합 연속 {streak}/{self.game.MAX_NO_MERGE_STREAK}"
        else:
            right_text = "방향키 / WASD / 드래그"
        right_s = f.render(right_text, True, col if self.game.settings.no_merge_limit else t.text_secondary)
        self.screen.blit(right_s, (L.footer_rect.right - right_s.get_width(), L.footer_rect.y + 4))

    def _draw_floating_texts(self) -> None:
        for ft in self.floating_texts:
            t_norm = ft.elapsed / ft.duration
            alpha = int(255 * (1.0 - ease_out_cubic(t_norm)))
            font = self.fonts.get(ft.font_size, bold=True)
            surf = font.render(ft.text, True, ft.color)
            surf.set_alpha(max(0, alpha))
            self.screen.blit(surf, surf.get_rect(center=(int(ft.x), int(ft.y))))

    def _draw_end_overlay(self, mouse_pos: tuple[int, int]) -> None:
        if self.overlay_alpha <= 0.02 or self.settings_open:
            return
        L = self.layout
        t = self.theme
        alpha_scale = self.overlay_alpha

        ov = self.surfaces.rounded_rect(
            L.board_rect.width,
            L.board_rect.height,
            16,
            t.overlay_bg,
        ).copy()
        ov.set_alpha(int(255 * alpha_scale))
        self.screen.blit(ov, L.board_rect.topleft)

        if alpha_scale < 0.35:
            return

        cx, cy = L.board_rect.centerx, L.board_rect.centery
        is_win = self.game.won and not self.game.keep_playing and not self.game.game_over

        title_text = "2048 달성!" if is_win else "Game Over"
        title_col = t.accent if is_win else t.text_primary
        f_title = self.fonts.get(38, bold=True)
        title_s = f_title.render(title_text, True, title_col)
        self.screen.blit(title_s, title_s.get_rect(center=(cx, cy - 64)))

        if is_win:
            sub_text = f"현재 점수 {self.game.score:,}점 · 계속 플레이할 수 있습니다"
        else:
            sub_text = self.game.game_over_reason or "게임이 종료되었습니다."
        f_sub = self.fonts.get(15, bold=False)
        sub_s = f_sub.render(sub_text, True, t.text_secondary)
        self.screen.blit(sub_s, sub_s.get_rect(center=(cx, cy - 22)))

        if self.game.game_over:
            if self.game.settings.turn_score_bonus:
                detail = f"기본 {self.game.score:,} + 턴 보너스 {self.game.turn_bonus:,} = 총 {self.game.effective_score:,}점"
            else:
                detail = f"최종 점수 {self.game.effective_score:,}점 · {self.game.turn}턴"
            det_s = self.fonts.get(16, bold=True).render(detail, True, t.text_primary)
            self.screen.blit(det_s, det_s.get_rect(center=(cx, cy + 12)))

        # Overlay buttons
        specs: list[tuple[str, str, bool]] = []
        if is_win:
            specs.append(("continue", "계속하기", True))
            specs.append(("new_game", "새 게임", False))
        else:
            if self.game.can_undo:
                specs.append(("undo", "되돌리기", False))
            specs.append(("new_game", "다시 시작", True))

        bw = 130
        bh = 42
        gap = 14
        total_w = len(specs) * bw + (len(specs) - 1) * gap
        start_x = cx - total_w // 2
        for i, (action, label, primary) in enumerate(specs):
            r = pygame.Rect(start_x + i * (bw + gap), cy + 48, bw, bh)
            btn = ButtonRect(action=action, rect=r, label=label, enabled=True, primary=primary)
            self.buttons.append(btn)
            self._draw_button(btn, mouse_pos, font_size=15, radius=10)

    def _modal_card_rect(self) -> pygame.Rect:
        L = self.layout
        w = min(430, L.width - 40)
        h = 412
        return pygame.Rect((L.width - w) // 2, (L.height - h) // 2, w, h)

    def _draw_settings_modal(self, mouse_pos: tuple[int, int]) -> None:
        self.modal_buttons.clear()
        if self.modal_alpha <= 0.03:
            return
        L = self.layout
        t = self.theme

        backdrop = pygame.Surface((L.width, L.height), pygame.SRCALPHA)
        backdrop.fill((0, 0, 0, int(135 * self.modal_alpha)))
        self.screen.blit(backdrop, (0, 0))

        card = self._modal_card_rect()
        shadow = self.surfaces.rounded_rect(card.width, card.height, 18, (0, 0, 0, 75))
        self.screen.blit(shadow, (card.x, card.y + 8))

        card_surf = self.surfaces.rounded_rect(
            card.width, card.height, 16, t.modal_bg, t.card_border, 1
        )
        self.screen.blit(card_surf, card.topleft)

        # Header
        f_hdr = self.fonts.get(22, bold=True)
        hdr_s = f_hdr.render("게임 설정", True, t.text_primary)
        self.screen.blit(hdr_s, (card.x + 24, card.y + 22))

        # Grid size selector (3..8)
        f_sec = self.fonts.get(14, bold=True)
        sec1 = f_sec.render("보드 크기 (난이도)", True, t.text_secondary)
        self.screen.blit(sec1, (card.x + 24, card.y + 66))

        sizes = [3, 4, 5, 6, 7, 8]
        pill_gap = 8
        avail_w = card.width - 48
        pill_w = (avail_w - pill_gap * (len(sizes) - 1)) / len(sizes)
        for i, sz in enumerate(sizes):
            rx = int(round(card.x + 24 + i * (pill_w + pill_gap)))
            r = pygame.Rect(rx, card.y + 92, int(round(pill_w)), 36)
            selected = self.draft_settings.grid_size == sz
            btn = ButtonRect(
                action=f"size_{sz}",
                rect=r,
                label=f"{sz}x{sz}",
                enabled=True,
                primary=selected,
            )
            self.modal_buttons.append(btn)
            self._draw_button(btn, mouse_pos, font_size=13, radius=8)

        # Rule toggles
        sec2 = f_sec.render("추가 규칙", True, t.text_secondary)
        self.screen.blit(sec2, (card.x + 24, card.y + 146))

        toggles = [
            ("toggle_turn_bonus", "turn_score_bonus", "턴 수 점수 반영", "종료 시 (턴 × 20)점 보너스"),
            ("toggle_no_merge", "no_merge_limit", "3턴 연속 미병합 종료", "병합 없이 3회 이동 시 게임 오버"),
            ("toggle_random_spawn", "random_power_spawn", "랜덤 숫자 블록 생성", "2~128 사이 2의 거듭제곱 등장"),
        ]
        row_y = card.y + 174
        for action, attr, title, desc in toggles:
            row_rect = pygame.Rect(card.x + 24, row_y, card.width - 48, 48)
            row_bg = self.surfaces.rounded_rect(row_rect.width, row_rect.height, 10, t.card_bg)
            self.screen.blit(row_bg, row_rect.topleft)

            t_s = self.fonts.get(14, bold=True).render(title, True, t.text_primary)
            d_s = self.fonts.get(11, bold=False).render(desc, True, t.text_secondary)
            self.screen.blit(t_s, (row_rect.x + 12, row_rect.y + 6))
            self.screen.blit(d_s, (row_rect.x + 12, row_rect.y + 26))

            # Animated switch
            sw_rect = pygame.Rect(row_rect.right - 56, row_rect.y + 12, 44, 24)
            anim_v = self.toggle_anims[attr]
            sw_col = tuple(
                int(t.toggle_off[k] + (t.toggle_on[k] - t.toggle_off[k]) * anim_v)
                for k in range(3)
            )
            sw_bg = self.surfaces.rounded_rect(sw_rect.width, sw_rect.height, 12, sw_col)
            self.screen.blit(sw_bg, sw_rect.topleft)
            knob_x = int(round(sw_rect.x + 12 + anim_v * 20))
            pygame.draw.circle(self.screen, (255, 255, 255), (knob_x, sw_rect.centery), 9)

            self.modal_buttons.append(ButtonRect(action=action, rect=row_rect, label=""))
            row_y += 56

        # Action footer
        btn_y = card.bottom - 56
        cancel_btn = ButtonRect(
            action="close_modal",
            rect=pygame.Rect(card.x + 24, btn_y, 110, 38),
            label="취소",
            enabled=True,
            primary=False,
        )
        apply_label = (
            "적용 및 새 게임"
            if self.draft_settings.grid_size != self.game.settings.grid_size
            else "적용"
        )
        apply_btn = ButtonRect(
            action="apply_modal",
            rect=pygame.Rect(card.right - 24 - 160, btn_y, 160, 38),
            label=apply_label,
            enabled=True,
            primary=True,
        )
        self.modal_buttons.extend([cancel_btn, apply_btn])
        self._draw_button(cancel_btn, mouse_pos, font_size=14, radius=10)
        self._draw_button(apply_btn, mouse_pos, font_size=14, radius=10)

    def render(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        self.screen.fill(self.theme.bg)
        self._draw_header()
        self._draw_toolbar(mouse_pos)
        self._draw_board()
        self._draw_footer()
        self._draw_floating_texts()
        self._draw_end_overlay(mouse_pos)
        self._draw_settings_modal(mouse_pos)
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(self.FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.render()
        pygame.quit()


def main() -> None:
    app = GameApp()
    app.run()


if __name__ == "__main__":
    main()
