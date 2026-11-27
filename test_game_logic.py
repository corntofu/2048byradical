"""Unit and headless Pygame smoke tests for 2048byradical."""

from __future__ import annotations

import os
from pathlib import Path
import random
import tempfile
import unittest

import function
from game_logic import (
    BestScoreStore,
    Direction,
    Game2048,
    GameSettings,
    can_board_move,
    slide_and_merge_board,
    spawn_tile,
)


class TestSlideAndMerge(unittest.TestCase):
    def test_left_merge_rules(self) -> None:
        board = [
            [2, 2, 2, 2],
            [2, 2, 4, 0],
            [4, 2, 2, 0],
            [2, 0, 2, 4],
        ]
        next_b, res = slide_and_merge_board(board, Direction.LEFT)
        self.assertEqual(
            next_b,
            [
                [4, 4, 0, 0],
                [4, 4, 0, 0],
                [4, 4, 0, 0],
                [4, 4, 0, 0],
            ],
        )
        # Scores: (4+4) + 4 + 4 + 4 = 20
        self.assertEqual(res.score_gained, 20)
        self.assertTrue(res.changed)
        self.assertTrue(res.merged_any)
        # Input board must remain untouched
        self.assertEqual(board[0], [2, 2, 2, 2])

    def test_all_four_directions(self) -> None:
        board = [
            [0, 2, 0, 2],
            [4, 0, 4, 0],
            [0, 0, 8, 8],
            [2, 4, 8, 16],
        ]
        right_b, _ = slide_and_merge_board(board, Direction.RIGHT)
        self.assertEqual(right_b[0], [0, 0, 0, 4])
        self.assertEqual(right_b[1], [0, 0, 0, 8])
        self.assertEqual(right_b[2], [0, 0, 0, 16])
        self.assertEqual(right_b[3], [2, 4, 8, 16])

        col_board = [
            [2, 0, 4],
            [2, 4, 4],
            [4, 4, 4],
        ]
        up_b, up_res = slide_and_merge_board(col_board, Direction.UP)
        self.assertEqual(
            up_b,
            [
                [4, 8, 8],
                [4, 0, 4],
                [0, 0, 0],
            ],
        )
        self.assertEqual(up_res.score_gained, 4 + 8 + 8)

        down_b, down_res = slide_and_merge_board(col_board, Direction.DOWN)
        self.assertEqual(
            down_b,
            [
                [0, 0, 0],
                [4, 0, 4],
                [4, 8, 8],
            ],
        )
        self.assertEqual(down_res.score_gained, 4 + 8 + 8)

    def test_noop_move_detection(self) -> None:
        board = [
            [2, 4, 8, 16],
            [0, 0, 0, 0],
            [2, 0, 0, 0],
            [4, 2, 0, 0],
        ]
        next_b, res = slide_and_merge_board(board, Direction.LEFT)
        self.assertEqual(next_b, board)
        self.assertFalse(res.changed)
        self.assertEqual(res.score_gained, 0)
        self.assertFalse(res.merged_any)

    def test_tile_move_tracking_exact(self) -> None:
        board = [
            [0, 2, 0, 2],
            [0, 0, 4, 0],
            [0, 0, 0, 0],
            [0, 0, 0, 0],
        ]
        _, res = slide_and_merge_board(board, Direction.LEFT)
        moved_pairs = {(m.from_pos, m.to_pos, m.value, m.merged) for m in res.moves}
        self.assertIn(((0, 1), (0, 0), 2, True), moved_pairs)
        self.assertIn(((0, 3), (0, 0), 2, True), moved_pairs)
        self.assertIn(((1, 2), (1, 0), 4, False), moved_pairs)
        self.assertEqual(len(res.merges), 1)
        self.assertEqual(res.merges[0].pos, (0, 0))
        self.assertEqual(res.merges[0].value, 4)


class TestGameStateAndRules(unittest.TestCase):
    def _make_game(self, **kwargs) -> tuple[Game2048, tempfile.TemporaryDirectory]:
        tmp = tempfile.TemporaryDirectory()
        store = BestScoreStore(Path(tmp.name) / "scores.json")
        settings = GameSettings(**kwargs)
        game = Game2048(settings=settings, rng=random.Random(42), score_store=store)
        return game, tmp

    def test_can_board_move(self) -> None:
        stuck = [
            [2, 4, 2, 4],
            [4, 2, 4, 2],
            [2, 4, 2, 4],
            [4, 2, 4, 2],
        ]
        self.assertFalse(can_board_move(stuck))

        vert_pair = [
            [2, 4, 2, 4],
            [4, 2, 4, 2],
            [2, 4, 2, 4],
            [4, 2, 2, 8],
        ]
        self.assertTrue(can_board_move(vert_pair))

    def test_invalid_move_does_not_spawn_or_advance_turn(self) -> None:
        game, tmp = self._make_game(grid_size=4)
        try:
            game.board = [
                [2, 4, 8, 16],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
            ]
            res = game.move(Direction.UP)
            self.assertFalse(res.changed)
            self.assertIsNone(res.spawned)
            self.assertEqual(game.turn, 0)
            self.assertEqual(sum(1 for r in game.board for c in r if c != 0), 4)
        finally:
            tmp.cleanup()

    def test_undo_restores_previous_state(self) -> None:
        game, tmp = self._make_game(grid_size=4)
        try:
            game.board = [
                [2, 2, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
            ]
            before = [row[:] for row in game.board]
            res = game.move(Direction.LEFT)
            self.assertTrue(res.changed)
            self.assertEqual(game.score, 4)
            self.assertEqual(game.turn, 1)
            self.assertTrue(game.undo())
            self.assertEqual(game.board, before)
            self.assertEqual(game.score, 0)
            self.assertEqual(game.turn, 0)
            self.assertFalse(game.undo())
        finally:
            tmp.cleanup()

    def test_set1_set2_set3_rules(self) -> None:
        # set2: 3 consecutive non-merge moves end game; set1: turn * 20 bonus
        game, tmp = self._make_game(
            grid_size=4,
            turn_score_bonus=True,
            no_merge_limit=True,
            random_power_spawn=False,
        )
        try:
            game.board = [
                [2, 0, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
            ]
            for d in (Direction.RIGHT, Direction.DOWN, Direction.LEFT):
                if game.game_over:
                    break
                # Keep board clear enough to guarantee non-merging slides
                game.board = [
                    [2 if d == Direction.RIGHT else 0, 0, 0, 2 if d != Direction.RIGHT else 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                    [0, 0, 0, 0],
                ]
                game.move(d)
            self.assertEqual(game.no_merge_streak, 3)
            self.assertTrue(game.game_over)
            self.assertEqual(game.turn_bonus, 60)
            self.assertEqual(game.effective_score, game.score + 60)
        finally:
            tmp.cleanup()

        # set3: random power spawn produces valid powers of 2 in [2, 128]
        board = [[0] * 4 for _ in range(4)]
        rng = random.Random(123)
        values = set()
        for _ in range(16):
            ev = spawn_tile(board, random_power_spawn=True, rng=rng)
            self.assertIsNotNone(ev)
            values.add(ev.value)
        self.assertTrue(values.issubset({2, 4, 8, 16, 32, 64, 128}))

    def test_win_and_continue(self) -> None:
        game, tmp = self._make_game(grid_size=4)
        try:
            game.board = [
                [1024, 1024, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
                [0, 0, 0, 0],
            ]
            game.move(Direction.LEFT)
            self.assertTrue(game.won)
            self.assertFalse(game.keep_playing)
            # Blocked until player chooses continue
            blocked = game.move(Direction.DOWN)
            self.assertFalse(blocked.changed)
            game.continue_after_win()
            res = game.move(Direction.DOWN)
            self.assertTrue(res.changed)
        finally:
            tmp.cleanup()


class TestLegacyFunctionCompatibility(unittest.TestCase):
    def test_no_shallow_copy_mutation_and_full_board_safe(self) -> None:
        original = [
            [2, 4, 2, 4],
            [4, 2, 4, 2],
            [2, 4, 2, 4],
            [4, 2, 4, 2],
        ]
        snapshot = [r[:] for r in original]
        out, direct, score = function.merging(1, original, 4)
        self.assertEqual(direct, 1)
        self.assertEqual(score, 0)
        self.assertEqual(original, snapshot)
        self.assertTrue(function.cntmax(out, 4))
        # Must not hang on full board
        full_after = function.blockset(original, 4, False)
        self.assertEqual(full_after, snapshot)


class TestPygameHeadlessSmoke(unittest.TestCase):
    def test_headless_app_lifecycle_and_rendering(self) -> None:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        import pygame
        from main import GameApp

        tmp = tempfile.TemporaryDirectory()
        store = BestScoreStore(Path(tmp.name) / "scores.json")
        app = GameApp(headless=True, score_store=store)
        try:
            # Render initial frame and advance animations
            for _ in range(5):
                app.update(0.05)
                app.render()

            # Trigger moves, undo, theme switch, settings modal, resize
            app.trigger_move(Direction.LEFT)
            app.trigger_move(Direction.DOWN)
            for _ in range(10):
                app.update(0.03)
                app.render()

            app.toggle_theme()
            app.open_settings()
            app.draft_settings.grid_size = 5
            app.draft_settings.turn_score_bonus = True
            app.draft_settings.no_merge_limit = True
            app.update(0.1)
            app.render()
            app.apply_settings()
            self.assertEqual(app.game.settings.grid_size, 5)

            app.trigger_undo()
            app.game.game_over = True
            app.game.game_over_reason = "테스트 종료"
            app.move_anim = None
            for _ in range(6):
                app.update(0.05)
                app.render()

            self.assertEqual(app.screen.get_size(), (app.DEFAULT_W, app.DEFAULT_H))
        finally:
            pygame.quit()
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
