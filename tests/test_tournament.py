import unittest

from c4.agents import rule_based_move
from experiments.positions import Opening
from experiments.tournament import Agent, Choice, play_game, schedule


class GameRunnerTests(unittest.TestCase):

    # after an odd length opening, player 2 moves next and wins
    def test_odd_opening_starts_with_seat_two_and_records_win(self):
        opening = Opening("win", (0, 6, 0, 6, 1, 6, 2))
        def unexpected(game):
            self.fail("seat 1 should never move")

        result = play_game(opening, unexpected, lambda game: Choice(6))
        self.assertEqual(result.winner, 2)
        self.assertEqual([(row.ply, row.seat, row.move) for row in result.decisions], [(8, 2, 6)])

    # test for where an illegal decision happens
    # an error should be returned, the choice True is invalid
    def test_illegal_choice_identifies_seat_and_ply(self):
        with self.assertRaisesRegex(ValueError, "seat 1.*ply 1"):
            play_game(Opening("empty", ()), lambda game: Choice(True), lambda game: Choice(0))

    # test for random decisions repeat
    # checks if func is getting copy of board
    def test_random_moves_repeat_and_agent_cannot_change_live_board(self):
        opening = Opening("empty", ())
        def mutating(game):
            move = rule_based_move(game)
            game.play(move, logs=False)
            return Choice(move)

        def run():
            result = play_game(opening, mutating, Agent("random").bind(3106))
            return result.winner, [row.move for row in result.decisions]

        self.assertEqual(run(), run())

    # checks if every config of two agents all have unique ids and confirms if agents swapped startings
    def test_schedule_swaps_seats_and_shares_random_seed_per_pair(self):
        opening = Opening("odd", (0, 1, 2, 3, 4))
        random_agent = Agent("random")
        agents = [random_agent, Agent("rule-based"), Agent("minimax", 3), Agent("alpha-beta", 3)]
        games = list(schedule([opening], agents))
        self.assertEqual(len({game.id for game in games}), 12)
        for first, second in zip(games[::2], games[1::2]):
            self.assertEqual((first.first, first.second), (second.second, second.first))
            self.assertEqual(first.seed_for(random_agent, 10), second.seed_for(random_agent, 10))
