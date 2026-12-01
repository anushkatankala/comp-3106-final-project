from collections import Counter
import unittest

from c4 import Game, MoveResult
from c4.evaluation import WINDOWS, evaluate_basic


def replay(moves):
    game = Game()
    for column in moves:
        if game.play(column, logs=False) != MoveResult.SUCCESS:
            raise AssertionError(f"Illegal move in fixture: {moves}")
    return game


class BasicEvaluationTests(unittest.TestCase):
    def test_windows_cover_every_direction_without_duplicates(self):
        self.assertEqual(len(WINDOWS), 69)
        self.assertEqual(len(set(WINDOWS)), 69)
        spans = Counter(
            (window[-1][0] - window[0][0], window[-1][1] - window[0][1])
            for window in WINDOWS
        )
        self.assertEqual(spans, {(0, 3): 24, (3, 0): 21, (3, 3): 12, (3, -3): 12})
        self.assertIn(((2, 6), (3, 5), (4, 4), (5, 3)), WINDOWS)

    def test_empty_board_and_bottom_center_disc(self):
        self.assertEqual(evaluate_basic(Game(), 1), 0)
        center = replay([3])
        # The disc adds one point in each of seven windows plus three for center.
        self.assertEqual(evaluate_basic(center, 1), 10)
        self.assertEqual(evaluate_basic(center, 2), -10)

    def test_mixed_window_does_not_score_for_either_player(self):
        # Player 1 has two unblocked windows and player 2 has three.
        self.assertEqual(evaluate_basic(replay([0, 1]), 1), -1)

    def test_mirroring_columns_preserves_score(self):
        moves = [0, 3, 1, 3, 0]
        self.assertEqual(
            evaluate_basic(replay(moves), 1),
            evaluate_basic(replay([6 - column for column in moves]), 1),
        )
