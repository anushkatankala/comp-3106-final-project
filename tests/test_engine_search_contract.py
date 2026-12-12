import unittest

from c4 import Game, MoveResult


class EngineSearchContractTests(unittest.TestCase):
    def test_successful_moves_switch_player_and_use_the_correct_disc(self):
        # both players drop in the same column so we can check turn order and discs
        game = Game(p1="First", p2="Second")
        self.assertEqual((game.current_player, game.whose_turn()), (1, "First"))
        self.assertEqual(game.play(3, logs=False), MoveResult.SUCCESS)
        self.assertEqual((game.current_player, game.whose_turn()), (2, "Second"))
        self.assertEqual(game.play(3, logs=False), MoveResult.SUCCESS)
        self.assertEqual((game.current_player, game.whose_turn()), (1, "First"))
        self.assertEqual([game.board[row][3] for row in (0, 1)], [1, 2])

    def test_rejected_move_preserves_turn_and_player(self):
        # column 7 is outside the board, so player 2 should still get the next turn
        game = Game()
        self.assertEqual(game.play(3, logs=False), MoveResult.SUCCESS)
        self.assertEqual(game.play(7, logs=False), MoveResult.INVALID_COLUMN)
        self.assertEqual((game.turn, game.current_player), (1, 2))

    def test_winner_is_the_player_who_placed_the_last_disc(self):
        # player 2 wins on the last drop even though the turn then switches to player 1
        game = Game()
        for column in (6, 0, 6, 1, 5, 2, 5, 3):
            self.assertEqual(game.play(column, logs=False), MoveResult.SUCCESS)
        self.assertTrue(game.over)
        self.assertEqual(game.winner, 2)
        self.assertEqual(game.current_player, 1)
