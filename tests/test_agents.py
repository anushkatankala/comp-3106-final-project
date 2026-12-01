import random
import unittest

from c4 import Game
from c4.agents import random_move


class RandomAgentTests(unittest.TestCase):
    def test_chooses_legal_moves_without_mutating_game(self):
        game = Game()
        for _ in range(6):
            game.play(0, logs=False)
        before = game.copy()
        rng = random.Random(3106)
        for _ in range(100):
            self.assertIn(random_move(game, rng), game.legal_moves())
        self.assertEqual((game.board, game.turn, game.over, game.winner),
                         (before.board, before.turn, before.over, before.winner))

    def test_seed_reproduces_choices(self):
        game = Game()
        first, second = random.Random(3106), random.Random(3106)
        self.assertEqual([random_move(game, first) for _ in range(20)],
                         [random_move(game, second) for _ in range(20)])

    def test_default_generator_returns_legal_move(self):
        game = Game()
        self.assertIn(random_move(game), game.legal_moves())

    def test_terminal_game_returns_none(self):
        game = Game()
        for col in [0, 1, 0, 1, 0, 1, 0]:
            game.play(col, logs=False)
        self.assertIsNone(random_move(game, random.Random(1)))
