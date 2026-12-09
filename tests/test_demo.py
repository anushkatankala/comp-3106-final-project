import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from c4.agents import RuleReason, rule_based_decision
from demo import compare, human_turn, main, select_position


class DemoPlayTests(unittest.TestCase):
    def test_custom_position_uses_turn_parity_and_requires_a_live_board(self):
        game = select_position(moves="3, 1, 4").new_game()
        self.assertEqual(game.current_player, 2)
        self.assertEqual(game.turn, 3)
        self.assertEqual(game.board[0], [0, 2, 0, 1, 1, 0, 0])
        for sequence in ("3 nope", "7", "0 1 0 1 0 1 0", "3 3 3 3 3 3 3"):
            with self.subTest(sequence=sequence), self.assertRaises(ValueError):
                select_position(moves=sequence)

    def test_human_turn_retries_full_and_invalid_columns(self):
        game = select_position(moves="3 3 3 3 3 3").new_game()
        messages = io.StringIO()
        with patch("builtins.input", side_effect=["3", "oops", "7", "2"]), redirect_stdout(messages):
            human_turn(game)
        self.assertEqual(game.turn, 7)
        self.assertEqual(game.board[0][2], 1)
        self.assertIn("Column 3 is full", messages.getvalue())

    def test_live_agent_opens_from_saved_player_two_position_and_wins(self):
        messages = io.StringIO()
        with patch("builtins.input", side_effect=["", ""]), redirect_stdout(messages):
            main(["play", "--agent", "rule-based", "--position", "win-2-1", "--side", "1"])
        output = messages.getvalue()
        self.assertIn("Player 2 (O) to move", output)
        self.assertIn("takes an immediate win", output)
        self.assertIn("Player 2 wins.", output)

    def test_rule_reason_comes_from_the_selected_move(self):
        game = select_position("block-1-1").new_game()
        column, reason = rule_based_decision(game)
        self.assertEqual((column, reason), (4, RuleReason.BLOCK))
        self.assertEqual(game.turn, 12)


class DemoComparisonTests(unittest.TestCase):
    def test_live_searches_compare_same_position_and_pruning_counts(self):
        messages = io.StringIO()
        with redirect_stdout(messages):
            compare(select_position("empty"), "algorithm", 3, "basic")
        output = messages.getvalue()
        self.assertEqual(output.count("chose column 3 | score +14"), 2)
        self.assertIn("400 positions", output)
        self.assertIn("76 positions", output)
        self.assertIn("Same move and score: yes", output)

    def test_changing_only_the_heuristic_can_change_the_move(self):
        messages = io.StringIO()
        with redirect_stdout(messages):
            compare(select_position("open-001"), "heuristic", 3, "basic")
        output = messages.getvalue()
        self.assertIn("depth 3, basic chose column 3", output)
        self.assertIn("depth 3, threat-aware chose column 4", output)
        self.assertIn("Same chosen column: no", output)


class DemoReplayTests(unittest.TestCase):
    def test_replays_the_missed_block_from_the_saved_decisions(self):
        messages = io.StringIO()
        with patch("builtins.input", side_effect=["", ""]), redirect_stdout(messages):
            main(["replay", "--game", "random__rule-based__open-001__1", "--last", "2"])
        output = messages.getvalue()
        self.assertIn("Showing recorded drops 9-10", output)
        self.assertIn("Drop 9: random (Player 1) played column 4", output)
        self.assertIn("Drop 10: rule-based (Player 2) played column 3", output)
        self.assertIn("Player 2 wins.", output)
        self.assertNotIn("Drop 5:", output)

    def test_replays_final_drop_of_saved_draw(self):
        messages = io.StringIO()
        with patch("builtins.input", return_value=""), redirect_stdout(messages):
            main(["replay", "--game", "random__rule-based__open-094__2", "--last", "1"])
        self.assertIn("legal: [0]", messages.getvalue())
        self.assertIn("Draw.", messages.getvalue())
