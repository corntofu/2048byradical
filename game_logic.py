"""Core 2048 game logic with move-tracking metadata for smooth animations."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path
import random
from typing import Optional


class Direction(Enum):
    LEFT = "left"
    RIGHT = "right"
    UP = "up"
    DOWN = "down"


@dataclass
class GameSettings:
    """Configurable game rules matching and extending the original 2048byradical options."""

    grid_size: int = 4
    turn_score_bonus: bool = False      # set1: +20 score per turn at game over
    no_merge_limit: bool = False        # set2: game over after 3 consecutive non-merging moves
    random_power_spawn: bool = False    # set3: spawn random powers of 2 (2..128)

    def validate(self) -> None:
        if not 3 <= self.grid_size <= 8:
            raise ValueError(f"grid_size must be between 3 and 8, got {self.grid_size}")


@dataclass(frozen=True)
class TileMove:
    """Represents a single tile sliding (and possibly merging) during a move."""

    value: int
    from_pos: tuple[int, int]
    to_pos: tuple[int, int]
    merged: bool = False


@dataclass(frozen=True)
class MergeEvent:
    """Represents a merged destination cell and the resulting value."""

    pos: tuple[int, int]
    value: int


@dataclass(frozen=True)
class SpawnEvent:
    """Represents a newly spawned tile."""

    pos: tuple[int, int]
    value: int


@dataclass
class MoveResult:
    """Complete outcome of a move, including animation events."""

    changed: bool
    score_gained: int
    merged_any: bool
    moves: list[TileMove] = field(default_factory=list)
    merges: list[MergeEvent] = field(default_factory=list)
    spawned: Optional[SpawnEvent] = None


@dataclass
class _HistoryEntry:
    board: list[list[int]]
    score: int
    turn: int
    no_merge_streak: int
    won: bool
    keep_playing: bool


def copy_board(board: list[list[int]]) -> list[list[int]]:
    """Return a deep copy of a 2D integer board."""
    return [row[:] for row in board]


def create_empty_board(size: int) -> list[list[int]]:
    """Create an empty size x size board filled with zeros."""
    return [[0] * size for _ in range(size)]


def choose_spawn_value(
    random_power_spawn: bool = False,
    rng: Optional[random.Random] = None,
) -> int:
    """Select the value for a newly spawned tile."""
    r = rng or random
    if random_power_spawn:
        # Matches original set3 distribution: k = randrange(1, 15) - 7; clamp <= 0 to 1 -> 2^1 .. 2^7
        exp = max(1, r.randrange(1, 15) - 7)
        return 1 << exp
    # Classic 20% chance for 4, 80% chance for 2 (matches original k % 5 == 1)
    return 4 if r.randrange(0, 5) == 1 else 2


def spawn_tile(
    board: list[list[int]],
    random_power_spawn: bool = False,
    rng: Optional[random.Random] = None,
) -> Optional[SpawnEvent]:
    """Spawn a new tile into a uniformly chosen empty cell. Mutates board in place."""
    empty_cells = [
        (r, c)
        for r, row in enumerate(board)
        for c, val in enumerate(row)
        if val == 0
    ]
    if not empty_cells:
        return None

    r_gen = rng or random
    pos = r_gen.choice(empty_cells)
    value = choose_spawn_value(random_power_spawn=random_power_spawn, rng=r_gen)
    board[pos[0]][pos[1]] = value
    return SpawnEvent(pos=pos, value=value)


def can_board_move(board: list[list[int]]) -> bool:
    """Return True if at least one empty cell or mergeable adjacent pair exists."""
    n = len(board)
    for r in range(n):
        for c in range(n):
            val = board[r][c]
            if val == 0:
                return True
            if c + 1 < n and board[r][c + 1] == val:
                return True
            if r + 1 < n and board[r + 1][c] == val:
                return True
    return False


def _extract_lines(board: list[list[int]], direction: Direction) -> list[list[tuple[int, int, int]]]:
    """Extract directional lines of (row, col, value) ordered toward the slide target."""
    n = len(board)
    lines: list[list[tuple[int, int, int]]] = []
    if direction == Direction.LEFT:
        for r in range(n):
            lines.append([(r, c, board[r][c]) for c in range(n)])
    elif direction == Direction.RIGHT:
        for r in range(n):
            lines.append([(r, c, board[r][c]) for c in range(n - 1, -1, -1)])
    elif direction == Direction.UP:
        for c in range(n):
            lines.append([(r, c, board[r][c]) for r in range(n)])
    elif direction == Direction.DOWN:
        for c in range(n):
            lines.append([(r, c, board[r][c]) for r in range(n - 1, -1, -1)])
    else:
        raise ValueError(f"Unsupported direction: {direction}")
    return lines


def slide_and_merge_board(
    board: list[list[int]],
    direction: Direction,
) -> tuple[list[list[int]], MoveResult]:
    """Slide and merge a board in the given direction without mutating the input.

    Returns (new_board, MoveResult) with exact per-tile movement and merge metadata.
    """
    n = len(board)
    next_board = create_empty_board(n)
    moves: list[TileMove] = []
    merges: list[MergeEvent] = []
    score_gained = 0
    changed = False

    for line in _extract_lines(board, direction):
        # Coordinates along the target line in slide order
        target_coords = [(r, c) for r, c, _ in line]
        non_zero = [(r, c, val) for r, c, val in line if val != 0]

        write_idx = 0
        i = 0
        while i < len(non_zero):
            r1, c1, val1 = non_zero[i]
            dest_r, dest_c = target_coords[write_idx]

            if i + 1 < len(non_zero) and non_zero[i + 1][2] == val1:
                r2, c2, val2 = non_zero[i + 1]
                merged_val = val1 + val2
                next_board[dest_r][dest_c] = merged_val
                score_gained += merged_val

                moves.append(TileMove(value=val1, from_pos=(r1, c1), to_pos=(dest_r, dest_c), merged=True))
                moves.append(TileMove(value=val2, from_pos=(r2, c2), to_pos=(dest_r, dest_c), merged=True))
                merges.append(MergeEvent(pos=(dest_r, dest_c), value=merged_val))
                changed = True
                i += 2
            else:
                next_board[dest_r][dest_c] = val1
                moves.append(TileMove(value=val1, from_pos=(r1, c1), to_pos=(dest_r, dest_c), merged=False))
                if (r1, c1) != (dest_r, dest_c):
                    changed = True
                i += 1

            write_idx += 1

    result = MoveResult(
        changed=changed,
        score_gained=score_gained,
        merged_any=bool(merges),
        moves=moves,
        merges=merges,
    )
    return next_board, result


class BestScoreStore:
    """Persist best scores per grid size in a local JSON file."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or (Path(__file__).resolve().parent / ".2048_scores.json")
        self._scores: dict[str, int] = self._load()

    def _load(self) -> dict[str, int]:
        try:
            if self.path.exists():
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return {str(k): int(v) for k, v in data.items()}
        except (OSError, ValueError, TypeError):
            pass
        return {}

    def _save(self) -> None:
        try:
            self.path.write_text(json.dumps(self._scores, indent=2), encoding="utf-8")
        except OSError:
            pass

    def get(self, grid_size: int) -> int:
        return self._scores.get(str(grid_size), 0)

    def update(self, grid_size: int, score: int) -> int:
        key = str(grid_size)
        best = max(self._scores.get(key, 0), score)
        if best != self._scores.get(key, 0):
            self._scores[key] = best
            self._save()
        return best


class Game2048:
    """Stateful 2048 game session with undo, victory/endless mode, and rule options."""

    WIN_TILE = 2048
    MAX_NO_MERGE_STREAK = 3

    def __init__(
        self,
        settings: Optional[GameSettings] = None,
        rng: Optional[random.Random] = None,
        score_store: Optional[BestScoreStore] = None,
    ) -> None:
        self.settings = settings or GameSettings()
        self.settings.validate()
        self._rng = rng or random.Random()
        self._score_store = score_store or BestScoreStore()

        self.board: list[list[int]] = []
        self.score: int = 0
        self.best_score: int = self._score_store.get(self.settings.grid_size)
        self.turn: int = 0
        self.no_merge_streak: int = 0
        self.won: bool = False
        self.keep_playing: bool = False
        self.game_over: bool = False
        self.game_over_reason: str = ""
        self.initial_spawns: list[SpawnEvent] = []
        self._history: list[_HistoryEntry] = []

        self.reset()

    def reset(self, settings: Optional[GameSettings] = None) -> None:
        if settings is not None:
            settings.validate()
            self.settings = settings

        n = self.settings.grid_size
        self.board = create_empty_board(n)
        self.score = 0
        self.best_score = self._score_store.get(n)
        self.turn = 0
        self.no_merge_streak = 0
        self.won = False
        self.keep_playing = False
        self.game_over = False
        self.game_over_reason = ""
        self._history.clear()

        self.initial_spawns = []
        for _ in range(2):
            ev = spawn_tile(self.board, random_power_spawn=False, rng=self._rng)
            if ev is not None:
                self.initial_spawns.append(ev)

    @property
    def turn_bonus(self) -> int:
        return self.turn * 20 if self.settings.turn_score_bonus else 0

    @property
    def effective_score(self) -> int:
        return self.score + (self.turn_bonus if self.game_over else 0)

    @property
    def max_tile(self) -> int:
        return max(val for row in self.board for val in row)

    @property
    def can_undo(self) -> bool:
        return bool(self._history)

    def continue_after_win(self) -> None:
        if self.won:
            self.keep_playing = True

    def move(self, direction: Direction) -> MoveResult:
        """Attempt a move in the given direction. Invalid/no-op moves do not advance state."""
        if self.game_over or (self.won and not self.keep_playing):
            return MoveResult(changed=False, score_gained=0, merged_any=False)

        next_board, result = slide_and_merge_board(self.board, direction)
        if not result.changed:
            return result

        # Save snapshot for undo only on valid moves
        self._history.append(
            _HistoryEntry(
                board=copy_board(self.board),
                score=self.score,
                turn=self.turn,
                no_merge_streak=self.no_merge_streak,
                won=self.won,
                keep_playing=self.keep_playing,
            )
        )
        if len(self._history) > 100:
            self._history.pop(0)

        self.board = next_board
        self.turn += 1
        self.score += result.score_gained

        if result.merged_any:
            self.no_merge_streak = 0
        else:
            self.no_merge_streak += 1

        spawned = spawn_tile(
            self.board,
            random_power_spawn=self.settings.random_power_spawn,
            rng=self._rng,
        )
        result.spawned = spawned

        if not self.won and self.max_tile >= self.WIN_TILE:
            self.won = True

        # Check lose conditions
        if self.settings.no_merge_limit and self.no_merge_streak >= self.MAX_NO_MERGE_STREAK:
            self.game_over = True
            self.game_over_reason = "3턴 연속 병합 실패로 게임이 종료되었습니다."
        elif not can_board_move(self.board):
            self.game_over = True
            self.game_over_reason = "더 이상 이동할 수 있는 타일이 없습니다."

        current_total = self.effective_score
        if current_total > self.best_score:
            self.best_score = self._score_store.update(self.settings.grid_size, current_total)

        return result

    def undo(self) -> bool:
        """Restore the previous turn state. Returns True if undo succeeded."""
        if not self._history:
            return False
        entry = self._history.pop()
        self.board = entry.board
        self.score = entry.score
        self.turn = entry.turn
        self.no_merge_streak = entry.no_merge_streak
        self.won = entry.won
        self.keep_playing = entry.keep_playing
        self.game_over = False
        self.game_over_reason = ""
        return True
