"""Backwards-compatible helper functions powered by game_logic."""

from __future__ import annotations

import time
from typing import Iterable

from game_logic import (
    Direction,
    can_board_move,
    copy_board,
    create_empty_board,
    slide_and_merge_board,
    spawn_tile,
)

_DIRECTION_MAP = {
    1: Direction.LEFT,
    2: Direction.RIGHT,
    3: Direction.UP,
    4: Direction.DOWN,
}


def merging(direct: int, mapping: list[list[int]], n: int) -> tuple[list[list[int]], int, int]:
    """Slide and merge the board in direction (1=L, 2=R, 3=U, 4=D) without mutating input."""
    direction = _DIRECTION_MAP.get(direct, Direction.DOWN)
    board = copy_board(mapping)
    next_board, result = slide_and_merge_board(board, direction)
    return next_board, direct, result.score_gained


def mapmaker(n: int) -> list[list[int]]:
    """Create an n x n board with two initial tiles."""
    board = create_empty_board(n)
    for _ in range(2):
        spawn_tile(board, random_power_spawn=False)
    return board


def blockset(mapping: list[list[int]], n: int, set3: bool) -> list[list[int]]:
    """Spawn a new tile into a random empty cell without mutating input."""
    board = copy_board(mapping)
    spawn_tile(board, random_power_spawn=set3)
    return board


def cntmax(mapping: list[list[int]], n: int) -> bool:
    """Return True when the game is over (no empty cells and no mergeable neighbors)."""
    return not can_board_move(mapping)


def rule(mode: int = 1, delay: float = 0.0) -> None:
    """Print game rules (delay defaults to 0 for responsive CLI startup)."""
    _ = mode
    messages: Iterable[str] = (
        "일단 룰을 설명하기 전에 게임을 플레이해주셔서 감사합니다.\n",
        "이 게임은 2048이라는 게임이 원본으로, 수들끼리 상하좌우로 합치면서 점수를 많이 얻으면 승리합니다.\n",
        "합칠 때 상하좌우에 있는 같은 수 끼리 합칠 수 있으며, 만약 한 방향으로 밀면 다른 블록도 같이 밀립니다.\n",
        "재밌게 플레이 해주세요!",
    )
    for msg in messages:
        print(msg)
        if delay > 0:
            time.sleep(delay)


def setting(set1: bool, set2: bool, set3: bool) -> tuple[bool, bool, bool]:
    """Interactive CLI settings menu."""
    while True:
        print("-----------------------------------------------")
        print("                      설정                     ")
        print(f"   (1) 스코어에 턴 수 반영 : {'ON' if set1 else 'OFF'}")
        print(f"   (2) 세 턴 이상 병합 안할시 게임 종료 : {'ON' if set2 else 'OFF'}")
        print(f"   (3) 랜덤 생성 블록에 랜덤 숫자 : {'ON' if set3 else 'OFF'}")
        print()
        print("-----------------------------------------------")
        print()
        try:
            x = int(input("변경할 설정 선택, 설정 변경 그만하고 싶으면 다른 숫자 입력: "))
        except ValueError:
            print("다시 입력")
            continue

        if x == 1:
            set1 = not set1
        elif x == 2:
            set2 = not set2
        elif x == 3:
            set3 = not set3
        else:
            break
    return set1, set2, set3


def button() -> None:
    """Print CLI difficulty and command guide."""
    lines = (
        "------------------------------------------------------------------",
        "|            이 게임을 플레이 해 주셔서 감사합니다               |",
        "|                                                                |",
        "|                           2048                                 |",
        "|                                                                |",
        "|                         난이도                                 |",
        "|                         상: 3, 4                               |",
        "|                         중: 5                                  |",
        "|                         하: 6, 7, 8                            |",
        "|                                                                |",
        "|                         설정 : 5252                            |",
        "|                        게임 종료: 9999                         |",
        "------------------------------------------------------------------",
    )
    for line in lines:
        print(line)
