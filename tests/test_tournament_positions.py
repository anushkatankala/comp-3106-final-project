import unittest
from collections import Counter

from experiments.positions import OPENINGS, board_key, generate_openings, load_openings, replay_opening


class OpeningTests(unittest.TestCase):
    def test_frozen_openings_are_legal_unique_and_balanced(self):
        # loading checks the saved openings, then count whose turn comes next
        openings = load_openings(OPENINGS)
        players = Counter(replay_opening(row.moves).current_player for row in openings)
        self.assertEqual(players, {1: 50, 2: 50})
        # using the same seed should generate the same openings again
        self.assertEqual(generate_openings(3106), generate_openings(3106))

    def test_equivalent_move_sequences_and_mirrors_share_a_key(self):
        # first two reach the same board in a different order, third is its mirror
        sequences = [(0, 2, 1, 3), (1, 3, 0, 2), (6, 4, 5, 3)]
        self.assertEqual(len({board_key(replay_opening(moves)) for moves in sequences}), 1)

    def test_rejects_invalid_and_finished_openings(self):
        # check wrong types, out of range, a full column, and a game already won
        for moves in ((True,), (7,), (0,) * 7, (0, 1, 0, 1, 0, 1, 0)):
            with self.subTest(moves=moves), self.assertRaises(ValueError):
                replay_opening(moves)
