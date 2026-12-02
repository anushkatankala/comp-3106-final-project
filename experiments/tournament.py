"""Play complete games and run a seat-swapped Connect Four tournament."""

import argparse
import csv
import hashlib
import json
import platform
import subprocess
from collections.abc import Callable
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path
from random import Random
from time import perf_counter_ns

from c4 import Game, MoveResult
from c4.agents import random_move, rule_based_move
from c4.search import SearchStats, search_alpha_beta, search_minimax
from experiments.benchmark_search import current_revision
from experiments.positions import OPENINGS, Opening, load_openings, replay_opening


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


@dataclass(frozen=True)
class Match:
    opening: Opening
    leg: int
    first: Agent
    second: Agent

    @property
    def matchup(self):
        return "__".join(sorted((self.first.id, self.second.id)))

    @property
    def id(self):
        return f"{self.matchup}__{self.opening.id}__{self.leg}"

    def seed_for(self, agent: Agent, seed: int):
        if agent.algorithm != "random":
            return None
        # both seats get the same starting random stream in this opening pair
        key = json.dumps([seed, self.matchup, self.opening.id, agent.id]).encode("utf-8")
        return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def schedule(openings: list[Opening], agents: list[Agent]):
    if len(agents) < 2 or len({agent.id for agent in agents}) != len(agents):
        raise ValueError("Need at least two agents with distinct IDs")
    for first, second in combinations(agents, 2):
        for opening in openings:
            yield Match(opening, 1, first, second)
            yield Match(opening, 2, second, first)


def write_rows(path: Path, rows: list[dict]) -> None:
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run_tournament(openings_path: Path, agents: list[Agent], seed: int,
                   output: Path, limit: int | None = None) -> int:
    openings_file = openings_path.read_bytes()
    openings = load_openings(openings_path)
    if limit is not None and not 1 <= limit <= len(openings):
        raise ValueError("Opening limit is out of range")
    matches = list(schedule(openings[:limit], agents))
    try:
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=Path(__file__).resolve().parents[1], text=True,
        )
        dirty = bool(status.strip())
    except (OSError, subprocess.CalledProcessError):
        dirty = None

    output.mkdir(parents=True, exist_ok=False)
    manifest = {
        "status": "running", "seed": seed, "limit": limit,
        "revision": current_revision(), "tracked_changes": dirty,
        "python": platform.python_version(), "machine": platform.platform(),
        "opening_sha256": hashlib.sha256(openings_file).hexdigest(),
        "agents": [{"id": agent.id, **asdict(agent)} for agent in agents],
        "expected_games": len(matches),
    }

    def save_status():
        temporary = output / "run.json.tmp"
        temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        temporary.replace(output / "run.json")

    save_status()
    (output / "openings.json").write_bytes(openings_file)
    games, decisions = [], []
    try:
        for match in matches:
            first_seed = match.seed_for(match.first, seed)
            second_seed = match.seed_for(match.second, seed)
            result = play_game(match.opening, match.first.bind(first_seed), match.second.bind(second_seed))
            seat_agents = {1: match.first.id, 2: match.second.id}
            games.append({
                "game_id": match.id, "matchup": match.matchup, "opening_id": match.opening.id,
                "leg": match.leg, "seat_1": match.first.id, "seat_2": match.second.id,
                "next_seat": len(match.opening.moves) % 2 + 1, "winner_seat": result.winner,
                "winner_agent": seat_agents.get(result.winner, ""), "decisions": len(result.decisions),
                "seed_1": first_seed, "seed_2": second_seed,
            })
            for decision in result.decisions:
                stats = decision.stats
                decisions.append({
                    "game_id": match.id, "ply": decision.ply, "seat": decision.seat,
                    "agent": seat_agents[decision.seat], "move": decision.move,
                    "elapsed_ns": decision.elapsed_ns, "score": decision.score,
                    "nodes_visited": stats.nodes_visited if stats else None,
                    "terminal_leaves": stats.terminal_leaves if stats else None,
                    "heuristic_leaves": stats.heuristic_leaves if stats else None,
                    "cutoffs": stats.cutoffs if stats else None,
                })
        write_rows(output / "games.csv", games)
        write_rows(output / "decisions.csv", decisions)
    except Exception as error:
        manifest.update(status="failed", error=f"{match.id}: {error}")
        save_status()
        raise RuntimeError(manifest["error"]) from error
    manifest.update(status="complete", games=len(games), decisions=len(decisions))
    save_status()
    return len(games)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openings", type=Path, default=OPENINGS)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=3106)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--depth", type=int, choices=range(1, 43), default=3)
    parser.add_argument("--compare", choices=("round-robin", "heuristics", "depths"), default="round-robin")
    parser.add_argument("--other-depth", type=int, choices=range(1, 43), default=4)
    parser.add_argument("--heuristic", choices=("basic", "threat-aware"), default="basic")
    args = parser.parse_args()

    if args.compare == "heuristics":
        agents = [Agent("alpha-beta", args.depth, h) for h in ("basic", "threat-aware")]
    elif args.compare == "depths":
        agents = [Agent("alpha-beta", depth, args.heuristic) for depth in (args.depth, args.other_depth)]
    else:
        agents = [Agent("random"), Agent("rule-based"), Agent("minimax", args.depth),
                  Agent("alpha-beta", args.depth)]
    try:
        count = run_tournament(args.openings, agents, args.seed, args.output_dir, args.limit)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"Saved {count} games to {args.output_dir}")


if __name__ == "__main__":
    main()
