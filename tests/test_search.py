import random
import unittest

from c4 import Game, MoveResult
from c4.agents import alpha_beta_move, minimax_move
from c4.search import SearchStats, search_alpha_beta, search_minimax

DRAW = (
    6, 6, 5, 5, 3, 0, 3, 5, 2, 2, 6, 4, 6, 5, 5, 5, 6, 3, 1, 0, 0,
    3, 2, 4, 1, 6, 2, 3, 3, 2, 4, 2, 4, 4, 4, 1, 0, 1, 1, 0, 1, 0,
)
LAST_MOVE_WIN = (
    4, 2, 2, 1, 0, 0, 5, 4, 5, 3, 1, 5, 2, 1, 1, 4, 5, 4, 2, 3, 6,
    2, 3, 6, 1, 5, 0, 3, 4, 5, 0, 0, 3, 3, 1, 4, 6, 0, 6, 6, 2, 6,
)
PLAYER_TWO_WIN = (0, 6, 0, 6, 1, 6, 2)
MUST_BLOCK = (1, 0, 1, 0, 2, 0)
HORIZON = (5, 0, 5, 0, 4, 1, 5)
DOUBLE_THREAT = (5, 2, 2, 6, 6, 1, 4, 1, 2, 3, 5, 1)


def replay(moves):
    game = Game()
    for column in moves:
        if game.play(column, logs=False) != MoveResult.SUCCESS:
            raise AssertionError(f"Illegal move in fixture: {moves}")
    return game


def winning_players(board):
    """Scan complete lines independently of the engine's last-disc check."""
    winners = set()
    for row in range(6):
        for column in range(7):
            disc = board[row][column]
            if not disc:
                continue
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                if 0 <= row + 3 * dr < 6 and 0 <= column + 3 * dc < 7:
                    if all(board[row + i * dr][column + i * dc] == disc for i in (1, 2, 3)):
                        winners.add(disc)
    return winners


def exact_endgame(board, root_player):
    """Enumerate remaining moves directly on the board, with no heuristic."""
    def continuations(cells, player):
        for column in range(7):
            for row in range(6):
                if cells[row][column] == 0:
                    changed_row = cells[row][:column] + (player,) + cells[row][column + 1:]
                    child = cells[:row] + (changed_row,) + cells[row + 1:]
                    yield column, child
                    break

    def outcome(cells, player):
        winners = winning_players(cells)
        if winners:
            return 10_000 if root_player in winners else -10_000
        replies = [outcome(child, 3 - player) for _, child in continuations(cells, player)]
        if not replies:
            return 0
        return max(replies) if player == root_player else min(replies)

    board = tuple(tuple(row) for row in board)
    values = {
        column: outcome(child, 3 - root_player)
        for column, child in continuations(board, root_player)
    }
    best = max(values.values())
    return best, {column for column, score in values.items() if score == best}


class MinimaxTests(unittest.TestCase):
    def test_empty_board_scores_center_and_counts_one_ply(self):
        result = search_minimax(Game(), depth=1)
        self.assertEqual((result.move, result.score), (3, 10))
        self.assertEqual(result.stats, SearchStats(8, 0, 7, 0))

    def test_terminal_win_takes_precedence_on_last_searched_ply(self):
        game = replay(PLAYER_TWO_WIN)
        result = search_minimax(game, depth=1)
        self.assertEqual(game.current_player, 2)
        self.assertEqual((result.move, result.score), (6, 10_000))
        self.assertEqual(result.stats, SearchStats(8, 1, 6, 0))

    def test_min_node_considers_opponents_immediate_win(self):
        game = replay(MUST_BLOCK)
        self.assertEqual(search_minimax(game, depth=2).move, 0)

    def test_deeper_search_sees_past_the_first_ply(self):
        game = replay(HORIZON)
        shallow = search_minimax(game, depth=1)
        deeper = search_minimax(game, depth=2)
        self.assertEqual((shallow.move, shallow.score), (3, -1))
        self.assertEqual((deeper.move, deeper.score), (5, -53))

    def test_selects_a_legal_move_even_when_all_moves_lose(self):
        game = replay(DOUBLE_THREAT)
        result = search_minimax(game, depth=2)
        self.assertIn(result.move, game.legal_moves())
        self.assertEqual((result.move, result.score), (3, -10_000))

    def test_terminal_roots_have_no_move(self):
        for moves, winner, expected in ((DRAW, 0, 0), (LAST_MOVE_WIN, 2, -10_000)):
            with self.subTest(winner=winner):
                game = replay(moves)
                self.assertEqual(game.turn, 42)
                self.assertEqual(winning_players(game.board), {winner} if winner else set())
                result = search_minimax(game, depth=3)
                self.assertEqual((result.move, result.score), (None, expected))
                self.assertEqual(result.stats, SearchStats(1, 1, 0, 0))

    def test_late_game_values_match_independent_oracle(self):
        for ending in (DRAW, LAST_MOVE_WIN):
            for empty_cells in (1, 3, 5):
                with self.subTest(ending=ending, empty_cells=empty_cells):
                    moves = ending[:-empty_cells]
                    game = replay(moves)
                    self.assertFalse(winning_players(game.board))
                    expected_score, optimal_moves = exact_endgame(game.board, len(moves) % 2 + 1)
                    result = search_minimax(game, depth=empty_cells)
                    self.assertEqual(result.score, expected_score)
                    self.assertIn(result.move, optimal_moves)
                    self.assertEqual(result.stats.heuristic_leaves, 0)

    def test_repeatable_and_does_not_modify_the_input_game(self):
        game = replay([3, 2, 4, 3])
        before = game.copy()
        result = search_minimax(game, depth=3)
        self.assertEqual(search_minimax(game, depth=3), result)
        self.assertEqual(minimax_move(game, depth=3), result.move)
        self.assertEqual(vars(game), vars(before))

    def test_invalid_depth_and_heuristic_are_rejected(self):
        game = Game()
        for bad_depth in (True, 1.5, "2"):
            with self.subTest(depth=bad_depth), self.assertRaises(TypeError):
                search_minimax(game, depth=bad_depth)
        for bad_depth in (-1, 0, 43):
            with self.subTest(depth=bad_depth), self.assertRaises(ValueError):
                search_minimax(game, depth=bad_depth)
        with self.assertRaisesRegex(ValueError, "Unknown heuristic"):
            search_minimax(game, depth=1, heuristic="missing")


class AlphaBetaTests(unittest.TestCase):
    def test_empty_board_depth_two_prunes_without_changing_result(self):
        game = Game()
        plain = search_minimax(game, depth=2)
        pruned = search_alpha_beta(game, depth=2)
        self.assertEqual((pruned.move, pruned.score), (3, -3))
        self.assertEqual((plain.move, plain.score), (pruned.move, pruned.score))
        self.assertEqual(plain.stats, SearchStats(57, 0, 49, 0))
        self.assertEqual(pruned.stats, SearchStats(21, 0, 13, 6))

    def test_root_cutoff_bound_cannot_replace_a_better_move(self):
        game = replay([1, 0, 1, 4, 3])
        # Column 0 returns a bound of -26, but its full value is -39.
        for search in (search_minimax, search_alpha_beta):
            with self.subTest(search=search.__name__):
                result = search(game, depth=2)
                self.assertEqual((result.move, result.score), (1, -26))

    def test_threat_evaluation_exposes_a_block_at_depth_one(self):
        game = replay(HORIZON)
        for choose in (minimax_move, alpha_beta_move):
            with self.subTest(choose=choose.__name__):
                self.assertEqual(choose(game, depth=1, heuristic="basic"), 3)
                self.assertEqual(choose(game, depth=1, heuristic="threat-aware"), 5)

    def test_terminal_and_move_wrapper_match_minimax_contract(self):
        game = replay(PLAYER_TWO_WIN)
        before = game.copy()
        result = search_alpha_beta(game, depth=1)
        self.assertEqual(result, search_minimax(game, depth=1))
        self.assertEqual(alpha_beta_move(game, depth=1), result.move)
        self.assertEqual(vars(game), vars(before))
        finished = replay(LAST_MOVE_WIN)
        self.assertEqual(
            search_alpha_beta(finished, depth=1), search_minimax(finished, depth=1)
        )
        self.assertIsNone(alpha_beta_move(finished, depth=1))

    def test_seeded_legal_positions_match_full_search(self):
        rng = random.Random(3106)
        fixtures = [DRAW[:-5], LAST_MOVE_WIN[:-4], MUST_BLOCK, PLAYER_TWO_WIN]
        for length in (3, 4, 7, 8, 11, 12, 15, 16):
            game = Game()
            moves = []
            for _ in range(length):
                if game.over:
                    break
                column = rng.choice(game.legal_moves())
                moves.append(column)
                game.play(column, logs=False)
            if not game.over:
                fixtures.append(moves)

        for moves in fixtures:
            game = replay(moves)
            for heuristic in ("basic", "threat-aware"):
                for depth in (1, 2, 3):
                    with self.subTest(moves=moves, heuristic=heuristic, depth=depth):
                        plain = search_minimax(game, depth=depth, heuristic=heuristic)
                        pruned = search_alpha_beta(game, depth=depth, heuristic=heuristic)
                        self.assertEqual((plain.move, plain.score), (pruned.move, pruned.score))
                        self.assertLessEqual(pruned.stats.nodes_visited, plain.stats.nodes_visited)
