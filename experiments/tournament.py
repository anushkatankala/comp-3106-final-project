"""Play complete games and run a seat-swapped Connect Four tournament."""

from collections.abc import Callable
from dataclasses import dataclass
from random import Random
from time import perf_counter_ns

from c4 import Game, MoveResult
from c4.agents import random_move, rule_based_move
from c4.search import SearchStats, search_alpha_beta, search_minimax
from experiments.positions import Opening, replay_opening


@dataclass(frozen=True)
class Choice:
    move: int | None
    score: int | None = None
    stats: SearchStats | None = None


@dataclass(frozen=True)
class Agent:
    algorithm: str
    depth: int | None = None
    heuristic: str = "basic"

    @property
    def id(self) -> str:
        if self.depth is None:
            return self.algorithm
        return f"{self.algorithm}-{self.heuristic}-d{self.depth}"

    def bind(self, seed: int | None) -> Callable[[Game], Choice]:
        if self.algorithm == "random":
            rng = Random(seed)
            return lambda game: Choice(random_move(game, rng=rng))
        if self.algorithm == "rule-based":
            return lambda game: Choice(rule_based_move(game))

        search = {"minimax": search_minimax, "alpha-beta": search_alpha_beta}[self.algorithm]
        depth = self.depth
        if depth is None:
            raise ValueError("Search agents need a depth")

        def choose(game):
            result = search(game, depth=depth, heuristic=self.heuristic)
            return Choice(result.move, result.score, result.stats)

        return choose


@dataclass(frozen=True)
class Decision:
    ply: int
    seat: int
    move: int
    elapsed_ns: int
    score: int | None
    stats: SearchStats | None


@dataclass(frozen=True)
class GameResult:
    winner: int
    decisions: tuple[Decision, ...]


def play_game(
    opening: Opening, player_one: Callable[[Game], Choice], player_two: Callable[[Game], Choice]
) -> GameResult:
    game = replay_opening(opening.moves)
    players = {1: player_one, 2: player_two}
    decisions = []
    while not game.over:
        seat = game.current_player
        legal_moves = game.legal_moves()
        # the agent can only change its own copy
        snapshot = game.copy()
        started = perf_counter_ns()
        choice = players[seat](snapshot)
        elapsed = perf_counter_ns() - started
        if type(choice.move) is not int or choice.move not in legal_moves:
            raise ValueError(f"{opening.id}: seat {seat} chose {choice.move!r} at ply {game.turn + 1}")
        if game.play(choice.move, logs=False) != MoveResult.SUCCESS:
            raise RuntimeError(f"{opening.id}: engine rejected legal column {choice.move}")
        decisions.append(Decision(game.turn, seat, choice.move, elapsed, choice.score, choice.stats))
    return GameResult(game.winner, tuple(decisions))
