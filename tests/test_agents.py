import random
import unittest
from unittest.mock import Mock

from c4 import Game, MoveResult
from c4.agents import random_move, rule_based_move
from tests.engine_fixtures import DRAW, replay, snapshot


# player 1 wins in column 0 while other columns still have room
EARLY_WIN = (0, 1, 0, 1, 0, 1, 0)


class RandomAgentTests(unittest.TestCase):
    def test_seeded_streams_repeat_and_skip_full_columns(self):
        # fill the center with alternating discs so the game is still open
        game = replay((3,) * 6)
        before = snapshot(game)
        # separate rngs with the same seed should start in the same state
        first_rng = random.Random(3106)
        second_rng = random.Random(3106)

        # reuse each rng across calls to check the whole stream of choices
        first = [random_move(game, rng=first_rng) for _ in range(20)]
        second = [random_move(game, rng=second_rng) for _ in range(20)]
        self.assertEqual(first, second)
        # check none of the choices used the full column or changed the game
        self.assertTrue(set(first) <= {0, 1, 2, 4, 5, 6})
        self.assertEqual(snapshot(game), before)

    def test_supplied_generator_gets_the_legal_columns(self):
        game = replay((3,) * 6)
        rng = Mock()
        # pretend the rng always picks the last option it gets
        rng.choice.side_effect = lambda columns: columns[-1]

        # the agent should pass its legal choices to the rng and use its answer
        self.assertEqual(random_move(game, rng=rng), 6)
        rng.choice.assert_called_once_with([0, 1, 2, 4, 5, 6])

    def test_picks_the_only_open_column(self):
        # stop one drop before the draw so only one move is possible
        game = replay(DRAW[:-1])
        self.assertEqual(random_move(game), DRAW[-1])

    def test_returns_none_after_a_win_with_space_left(self):
        game = replay(EARLY_WIN)
        rng = Mock()
        # game is over so there should be no move and no call to the rng
        self.assertIsNone(random_move(game, rng=rng))
        rng.choice.assert_not_called()


class RuleBasedAgentTests(unittest.TestCase):
    def test_takes_immediate_win_before_block_for_either_player(self):
        # in each case the opponent also has a winning drop if given the turn
        cases = (
            ((0, 6, 0, 6, 0, 6), 1, 0),
            ((0, 6, 0, 6, 1, 6, 2), 2, 6),
        )
        for moves, player, expected in cases:
            with self.subTest(player=player):
                game = replay(moves)
                # save the board and turn to check choosing a move leaves them alone
                before = snapshot(game)
                move = rule_based_move(game)
                self.assertEqual(move, expected)
                self.assertEqual(snapshot(game), before)

                # play the chosen move on a copy to check who actually wins
                copy = game.copy()
                self.assertEqual(copy.play(move, logs=False), MoveResult.SUCCESS)
                self.assertEqual(copy.winner, player)

    def test_blocks_one_immediate_threat_for_either_player(self):
        # in both setups the other player has three stacked in column 0
        cases = (
            ((1, 0, 1, 0, 2, 0), 1),
            ((6, 1, 0, 1, 0, 2, 0), 2),
        )
        for moves, player in cases:
            with self.subTest(player=player):
                game = replay(moves)
                self.assertEqual(game.current_player, player)
                before = snapshot(game)
                # theres no win for the current player, so it should take the block
                self.assertEqual(rule_based_move(game), 0)
                self.assertEqual(snapshot(game), before)

    def test_uses_center_order_to_break_winning_move_ties(self):
        # either 1 or 5 completes the line, 1 comes first in the agent's order
        game = replay((2, 6, 3, 6, 4, 0))
        self.assertEqual(rule_based_move(game), 1)

    def test_uses_center_order_when_it_cannot_block_both_threats(self):
        # the opponent can win in 0 or 1, the agent can only block one
        game = replay((5, 2, 2, 6, 6, 1, 4, 1, 2, 3, 5, 1))
        # 1 comes before 0 in the center order
        self.assertEqual(rule_based_move(game), 1)

    def test_prefers_center_when_there_are_no_wins_or_blocks(self):
        # an empty board has no threats so it should pick the middle column
        self.assertEqual(rule_based_move(Game()), 3)
        # if the center fills up, 2 comes next in the order
        self.assertEqual(rule_based_move(replay((3,) * 6)), 2)

    def test_returns_none_after_a_win_with_space_left(self):
        # even with room on the board the rule based agent is done once someone wins
        self.assertIsNone(rule_based_move(replay(EARLY_WIN)))
