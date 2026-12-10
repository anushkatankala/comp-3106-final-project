from collections import Counter
import unittest

from c4 import Game, MoveResult
from c4.evaluation import WINDOWS, evaluate_basic, evaluate_threat_aware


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
        # 7 open lines + 3 for the center disc
        self.assertEqual(evaluate_basic(center, 1), 10)
        self.assertEqual(evaluate_basic(center, 2), -10)

    def test_mixed_window_does_not_score_for_either_player(self):
        # 2 open lines for player 1, 3 for player 2
        self.assertEqual(evaluate_basic(replay([0, 1]), 1), -1)

    def test_mirroring_columns_preserves_score(self):
        moves = [0, 3, 1, 3, 0]
        self.assertEqual(
            evaluate_basic(replay(moves), 1),
            evaluate_basic(replay([6 - column for column in moves]), 1),
        )


class ThreatEvaluationTests(unittest.TestCase):
    def test_playable_gap_on_current_turn_adds_column_and_tempo_points(self):
        game = replay([0, 6, 1, 6, 2, 5])
        before = game.copy()
        self.assertEqual(evaluate_basic(game, 1), 18)
        # 18 basic + 80 for the winning column + 120 for moving next
        self.assertEqual(evaluate_threat_aware(game, 1), 218)
        self.assertEqual(evaluate_threat_aware(game, 2), -218)
        self.assertEqual(vars(game), vars(before))

    def test_unsupported_gap_does_not_count_as_immediate_threat(self):
        game = replay([0, 0, 4, 3, 6, 0, 1, 4, 0, 6, 1, 1, 0, 2, 2, 2])
        # the gap is on row 2, but a disc would land on row 1
        self.assertEqual(game.find_next(3), 1)
        self.assertEqual(game.board[2][0:4], [2, 2, 2, 0])
        self.assertEqual(evaluate_threat_aware(game, 2), evaluate_basic(game, 2))

    def test_one_column_completing_two_lines_counts_once(self):
        game = replay([6, 1, 5, 1, 4, 4, 4, 2, 6, 4, 5, 6, 0, 4, 1, 0, 2, 0, 0])
        self.assertEqual(game.current_player, 2)
        self.assertEqual(evaluate_threat_aware(game, 1) - evaluate_basic(game, 1), 80)

    def test_separate_winning_columns_both_count(self):
        game = replay([5, 2, 2, 6, 6, 1, 4, 1, 2, 3, 5, 1])
        self.assertEqual(game.current_player, 1)
        self.assertEqual(evaluate_threat_aware(game, 1) - evaluate_basic(game, 1), -160)

    def test_when_both_can_win_the_tempo_favors_the_side_to_move(self):
        game = replay([0, 6, 0, 6, 1, 6, 2])
        self.assertEqual(game.current_player, 2)
        self.assertEqual(evaluate_threat_aware(game, 2) - evaluate_basic(game, 2), 120)

    def test_full_column_does_not_create_a_threat(self):
        game = replay([3] * 6)
        self.assertEqual(evaluate_threat_aware(game, 1), evaluate_basic(game, 1))
