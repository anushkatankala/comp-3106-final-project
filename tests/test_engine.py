import random
import unittest

from c4 import Game, MoveResult
from tests.engine_fixtures import DRAW, LAST_MOVE_WIN, replay, winning_players


# short move sequences that build the boards for the win tests
VERTICAL_WIN = (0, 1, 0, 1, 0, 1, 0)
# the last drop fills the gap between two pairs of player 1 discs
FIVE_IN_A_ROW = (0, 0, 1, 1, 3, 3, 4, 4, 2)
RISING_DIAGONAL = (0, 1, 1, 2, 4, 2, 2, 3, 4, 3, 5, 3, 3)
# flip the columns to test the diagonal going the other way
FALLING_DIAGONAL = tuple(6 - column for column in RISING_DIAGONAL)


def snapshot(game):
    # save the old cells so changes to the board wont change what we compare to
    board = tuple(tuple(row) for row in game.board)
    # save the turn and result too, a rejected drop should leave those alone
    return board, game.turn, game.current_player, game.over, game.winner


class EngineTests(unittest.TestCase):
    def test_fresh_game_and_first_drop_in_each_column(self):
        for column in range(7):
            with self.subTest(column=column):
                # start over for each column so player 1 always makes the first drop
                game = Game()
                self.assertEqual(game.board, [[0] * 7 for _ in range(6)])
                self.assertEqual(game.legal_moves(), list(range(7)))
                self.assertEqual((game.turn, game.current_player, game.over, game.winner),
                                 (0, 1, False, 0))

                # the first drop in any column should land in row 0
                self.assertEqual(game.play(column, logs=False), MoveResult.SUCCESS)
                expected = [[0] * 7 for _ in range(6)]
                expected[0][column] = 1
                self.assertEqual(game.board, expected)

    def test_discs_stack_and_a_full_column_rejects_the_next_drop(self):
        # 6 drops fill the column, alternating players keeps it from being a win
        game = replay((3,) * 6)
        self.assertEqual([row[3] for row in game.board], [1, 2, 1, 2, 1, 2])
        self.assertEqual(game.legal_moves(), [0, 1, 2, 4, 5, 6])
        # only the filled column is out of play and trying it again should do nothing
        before = snapshot(game)
        self.assertEqual(game.play(3, logs=False), MoveResult.COLUMN_FULL)
        self.assertEqual(snapshot(game), before)

    def test_invalid_columns_leave_the_game_unchanged(self):
        # already have discs on the board so we can check they stay in place
        game = replay((3, 4))
        before = snapshot(game)
        # check both bad column numbers and values that arent valid column types
        for column in (-1, 7, 2.5, "2", True, False, None):
            with self.subTest(column=column):
                self.assertEqual(game.play(column, logs=False), MoveResult.INVALID_COLUMN)
                self.assertEqual(snapshot(game), before)

    def test_wins_in_each_direction_and_with_five_in_a_row(self):
        cases = {
            "vertical": VERTICAL_WIN,
            "horizontal": (0, 6, 1, 6, 2, 5, 3),
            "rising diagonal": RISING_DIAGONAL,
            "falling diagonal": FALLING_DIAGONAL,
            "five in a row": FIVE_IN_A_ROW,
        }
        for direction, moves in cases.items():
            with self.subTest(direction=direction):
                # check that the win only happens after the last drop
                game = replay(moves[:-1])
                self.assertFalse(game.over)
                self.assertEqual(game.winner, 0)
                # this drop should count toward the turn even though it ends the game
                self.assertEqual(game.play(moves[-1], logs=False), MoveResult.SUCCESS)
                self.assertTrue(game.over)
                self.assertEqual(game.winner, 1)
                self.assertEqual(game.turn, len(moves))

    def test_a_gap_or_an_opponent_disc_breaks_a_line(self):
        # player 1 has 4 discs in the row but they arent all connected
        cases = (
            (FIVE_IN_A_ROW[:-1], [1, 1, 0, 1, 1, 0, 0]),
            ((0, 2, 1, 6, 3, 6, 4), [1, 1, 2, 1, 1, 0, 2]),
        )
        for moves, bottom_row in cases:
            with self.subTest(moves=moves):
                game = replay(moves)
                # check we actually built the gap or the blocked line we wanted
                self.assertEqual(game.board[0], bottom_row)
                self.assertFalse(game.over)
                self.assertEqual(game.winner, 0)

    def test_last_drop_can_draw_or_win(self):
        # same number of drops, check if the last one makes a win or a draw
        for moves, winner in ((DRAW, 0), (LAST_MOVE_WIN, 2)):
            with self.subTest(winner=winner):
                # stop with one cell left, both boards should still be in play
                game = replay(moves[:-1])
                self.assertEqual((game.turn, game.over, game.winner), (41, False, 0))
                self.assertEqual(game.legal_moves(), [moves[-1]])
                # a win on a full board should still go to the winning player
                self.assertEqual(game.play(moves[-1], logs=False), MoveResult.SUCCESS)
                self.assertEqual((game.turn, game.over, game.winner), (42, True, winner))
                self.assertEqual(game.legal_moves(), [])

    def test_finished_game_rejects_drops_even_with_space_left(self):
        # end the game early so theres a column that could still fit a disc
        game = replay(VERTICAL_WIN)
        self.assertTrue(game.over)
        self.assertEqual(game.board[0][6], 0)
        self.assertEqual(game.legal_moves(), [])
        before = snapshot(game)
        # game over should come first even if the column is invalid
        for column in (6, -1):
            with self.subTest(column=column):
                self.assertEqual(game.play(column, logs=False), MoveResult.GAME_OVER)
                self.assertEqual(snapshot(game), before)

    def test_copy_and_original_can_be_played_independently(self):
        # copy the board one move before the win
        game = replay(VERTICAL_WIN[:-1])
        original = snapshot(game)
        copy = game.copy()
        self.assertEqual(snapshot(copy), original)

        # finish the game on the copy and check the original is still the same
        self.assertEqual(copy.play(0, logs=False), MoveResult.SUCCESS)
        self.assertEqual((copy.over, copy.winner), (True, 1))
        self.assertEqual(snapshot(game), original)

        # now make a different move on the original and check the copy stays won
        copied_win = snapshot(copy)
        self.assertEqual(game.play(2, logs=False), MoveResult.SUCCESS)
        self.assertFalse(game.over)
        self.assertEqual(snapshot(copy), copied_win)

    def test_seeded_games_follow_the_engine_contract_after_each_drop(self):
        for seed in range(20):
            # keep the random moves repeatable if a game fails
            rng = random.Random(seed)
            game = Game()
            moves = []
            # board has 42 cells so a game should never need more drops than that
            for turn in range(42):
                # get the legal columns from the board to compare with legal_moves
                available = [col for col in range(7) if game.board[5][col] == 0]
                with self.subTest(seed=seed, moves=tuple(moves)):
                    self.assertEqual(game.legal_moves(), available)
                    self.assertTrue(available)

                # save the moves so we can replay the exact board if a check fails
                column = rng.choice(available)
                moves.append(column)
                before = tuple(tuple(row) for row in game.board)
                # work out where the disc should land and whose disc it should be
                landing_row = next(row for row in range(6) if before[row][column] == 0)
                player = turn % 2 + 1
                with self.subTest(seed=seed, moves=tuple(moves)):
                    self.assertEqual(game.play(column, logs=False), MoveResult.SUCCESS)
                    # the new disc should be the only thing that changed on the board
                    expected = [list(row) for row in before]
                    expected[landing_row][column] = player
                    self.assertEqual(game.board, expected)
                    # one successful drop counts once and switches the player
                    self.assertEqual(game.turn, turn + 1)
                    self.assertEqual(game.current_player, 3 - player)
                    self.assertEqual(sum(cell != 0 for row in game.board for cell in row),
                                     game.turn)

                    # scan the whole board to check if the engine got the winner right
                    winners = winning_players(game.board)
                    self.assertEqual(winners, {game.winner} if game.winner else set())
                    # game ends once theres a winner or all 42 cells are filled
                    self.assertEqual(game.over, bool(winners) or game.turn == 42)
                    if game.over:
                        self.assertEqual(game.legal_moves(), [])
                if game.over:
                    break
