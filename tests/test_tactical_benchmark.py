import unittest
from collections import Counter

from experiments.positions import replay_opening
from experiments.tactical_benchmark import TACTICS, load_tactics, tactical_answer


class TacticalTests(unittest.TestCase):
    # check if saved cases both players and 24 total cases
    def test_frozen_cases_have_verified_labels_for_both_players(self):
        counts = Counter((case["category"], game.current_player)
                         for case, game in load_tactics(TACTICS))
        self.assertEqual(counts, {("win", 1): 6, ("win", 2): 6, ("block", 1): 6, ("block", 2): 6})

    # check if immediate win is chosen when both players have threats
    def test_winning_move_takes_priority_over_block(self):
        game = replay_opening((0, 6, 0, 6, 1, 6, 2))
        self.assertEqual(tactical_answer(game), ("win", [6]))

    # recognize required block and an ordinary board
    def test_required_block_and_ordinary_position(self):
        self.assertEqual(tactical_answer(replay_opening((1, 0, 1, 0, 2, 0))), ("block", [0]))
        self.assertEqual(tactical_answer(replay_opening(())), (None, []))
