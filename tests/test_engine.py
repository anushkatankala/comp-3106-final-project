import random
import unittest

from c4 import Game, MoveResult


DRAW = [6, 6, 5, 5, 3, 0, 3, 5, 2, 2, 6, 4, 6, 5, 5, 5, 6, 3, 1, 0, 0, 3, 2, 4, 1, 6, 2, 3, 3, 2, 4, 2, 4, 4, 4, 1, 0, 1, 1, 0, 1, 0]
LAST_WIN = [4, 2, 2, 1, 0, 0, 5, 4, 5, 3, 1, 5, 2, 1, 1, 4, 5, 4, 2, 3, 6, 2, 3, 6, 1, 5, 0, 3, 4, 5, 0, 0, 3, 3, 1, 4, 6, 0, 6, 6, 2, 6]


def winners(board):
    """Scan every possible four-cell window independently of the engine."""
    found = set()
    for r in range(6):
        for c in range(7):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(r + i * dr, c + i * dc) for i in range(4)]
                if all(0 <= y < 6 and 0 <= x < 7 for y, x in cells):
                    values = [board[y][x] for y, x in cells]
                    if values[0] and len(set(values)) == 1:
                        found.add(values[0])
    return found


def replay(sequence):
    game = Game()
    for col in sequence:
        if game.play(col, logs=False) != MoveResult.SUCCESS:
            raise AssertionError('Invalid or premature terminal sequence')
    return game


class EngineTests(unittest.TestCase):
    def test_initial_state(self):
        game = Game('Alice', 'Bob')
        self.assertEqual([len(row) for row in game.board], [7] * 6)
        self.assertTrue(all(cell == 0 for row in game.board for cell in row))
        self.assertEqual((game.turn, game.over, game.winner), (0, False, 0))
        self.assertEqual(game.whose_turn(), 'Alice')
        self.assertEqual(game.legal_moves(), list(range(7)))

    def test_stacking_and_turns(self):
        game = Game('Alice', 'Bob')
        for turn in range(6):
            self.assertEqual(game.play(3, logs=False), MoveResult.SUCCESS)
            self.assertEqual(game.board[turn][3], turn % 2 + 1)
            self.assertEqual(game.turn, turn + 1)
            self.assertEqual(game.whose_turn(), 'Bob' if turn % 2 == 0 else 'Alice')
        self.assertNotIn(3, game.legal_moves())
        before = game.copy()
        self.assertEqual(game.play(3, logs=False), MoveResult.COLUMN_FULL)
        self.assertEqual((game.board, game.turn), (before.board, before.turn))

    def test_invalid_columns_preserve_state(self):
        game = Game()
        before = game.copy()
        for col in (-1, 7):
            self.assertEqual(game.play(col, logs=False), MoveResult.INVALID_COLUMN)
            self.assertEqual((game.board, game.turn, game.over, game.winner),
                             (before.board, before.turn, before.over, before.winner))

    def test_vertical_and_horizontal_wins(self):
        for sequence, winner in [([0, 1, 0, 1, 0, 1, 0], 1),
                                 ([6, 0, 6, 1, 5, 2, 5, 3], 2)]:
            with self.subTest(sequence=sequence):
                game = replay(sequence)
                self.assertTrue(game.over)
                self.assertEqual(game.winner, winner)
                self.assertEqual(winners(game.board), {winner})
                self.assertEqual(game.legal_moves(), [])
                before = game.copy()
                self.assertEqual(game.play(2, logs=False), MoveResult.GAME_OVER)
                self.assertEqual((game.board, game.turn), (before.board, before.turn))

    def test_diagonal_wins_in_both_directions(self):
        sequence = [0, 1, 1, 2, 4, 2, 2, 3, 4, 3, 5, 3, 3]
        for moves in (sequence, [6 - c for c in sequence]):
            game = replay(moves)
            self.assertEqual(game.winner, 1)
            self.assertEqual(winners(game.board), {1})

    def test_draw_and_last_move_win(self):
        for sequence, expected in ((DRAW, 0), (LAST_WIN, 2)):
            with self.subTest(winner=expected):
                game = replay(sequence)
                self.assertTrue(game.over)
                self.assertEqual(game.turn, 42)
                self.assertEqual(game.winner, expected)
                self.assertEqual(winners(game.board), {expected} if expected else set())

    def test_copy_is_independent(self):
        game = replay([3])
        simulation = game.copy()
        simulation.play(2, logs=False)
        self.assertEqual((game.turn, game.board[0][2]), (1, 0))
        self.assertEqual((simulation.turn, simulation.board[0][2]), (2, 2))

    def test_seeded_games_against_independent_scan(self):
        rng = random.Random(3106)
        for _ in range(100):
            game = Game()
            while not game.over:
                col = rng.choice(game.legal_moves())
                before = sum(cell != 0 for row in game.board for cell in row)
                turn = game.turn
                self.assertEqual(game.play(col, logs=False), MoveResult.SUCCESS)
                self.assertEqual(game.turn, turn + 1)
                self.assertEqual(sum(cell != 0 for row in game.board for cell in row), before + 1)
                for column in range(7):
                    cells = [game.board[row][column] for row in range(6)]
                    self.assertNotIn((0, 1), list(zip(cells, cells[1:])))
                    self.assertNotIn((0, 2), list(zip(cells, cells[1:])))
                found = winners(game.board)
                self.assertEqual(found, {game.winner} if game.winner else set())
            self.assertEqual(game.legal_moves(), [])
