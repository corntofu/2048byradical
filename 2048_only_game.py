"""Improved CLI entry point for 2048byradical."""

from __future__ import annotations

import sys

import function
from game_logic import Direction, Game2048, GameSettings


def _print_board(game: Game2048) -> None:
    n = game.settings.grid_size
    width = max(4, len(str(max(2, game.max_tile))) + 1)
    border = "-" * (n * width + 2)
    print(f"현재 점수 : {game.score}  |  턴 : {game.turn}")
    print(border)
    for row in game.board:
        print(" " + "".join(f"{val if val else '.':>{width}}" for val in row))
    print(border)
    print()


def main() -> None:
    set1 = set2 = set3 = False
    while True:
        print("난이도(3~8)를 입력해 주세요 (도움말: 2021, 설정: 5252, 종료: 9999):")
        raw = sys.stdin.readline().strip()
        if not raw:
            continue
        try:
            n = int(raw)
        except ValueError:
            print("다시 입력해 주세요")
            continue

        if n == 5252:
            set1, set2, set3 = function.setting(set1, set2, set3)
        elif n == 2021:
            function.button()
        elif n == 9999:
            return
        elif 3 <= n <= 8:
            break
        else:
            print("난이도가 존재하지 않습니다")

    function.rule(1)
    settings = GameSettings(
        grid_size=n,
        turn_score_bonus=set1,
        no_merge_limit=set2,
        random_power_spawn=set3,
    )
    game = Game2048(settings=settings)

    while not game.game_over:
        _print_board(game)
        if game.won and not game.keep_playing:
            print("축하합니다! 2048 타일을 완성했습니다! 계속하시겠습니까? (y/n)")
            ans = sys.stdin.readline().strip().lower()
            if ans == "y":
                game.continue_after_win()
            else:
                break

        print("방향 입력 (L/R/U/D 또는 A/D/W/S, 되돌리기: Z, 종료: Q):")
        cmd = sys.stdin.readline().strip().lower()
        if cmd == "q":
            break
        if cmd == "z":
            if not game.undo():
                print("되돌릴 기록이 없습니다.")
            continue

        # Preserve original 'd' -> down compatibility when user uses L/R/U/D vs WASD:
        # Original prompt used L/R/U/D where D meant Down! Let's map L/R/U/D explicitly.
        legacy_map = {
            "l": Direction.LEFT,
            "r": Direction.RIGHT,
            "u": Direction.UP,
            "d": Direction.DOWN,
            "a": Direction.LEFT,
            "w": Direction.UP,
            "s": Direction.DOWN,
        }
        direction = legacy_map.get(cmd)
        if direction is None:
            print("올바른 방향을 입력해 주세요 (L/R/U/D).")
            continue

        result = game.move(direction)
        if not result.changed:
            print("해당 방향으로는 이동할 수 없습니다.")

    _print_board(game)
    if game.game_over_reason:
        print(game.game_over_reason)
    print("-----------------")
    print("   Game Over     ")
    if settings.turn_score_bonus:
        print(f"  기본 점수: {game.score}")
        print(f"  턴 보너스: +{game.turn_bonus} ({game.turn}턴)")
    print(f"  총 점수: {game.effective_score}")
    print("-----------------")


if __name__ == "__main__":
    main()
