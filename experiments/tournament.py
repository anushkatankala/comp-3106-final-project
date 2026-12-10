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

# stores one decision returned by an agent
@dataclass(frozen=True)
class Choice:
    move: int | None
    score: int | None = None
    stats: SearchStats | None = None

# helper class to describe a competitor, what the agent is
@dataclass(frozen=True)
class Agent:
    algorithm: str
    depth: int | None = None
    heuristic: str = "basic"

    # method for naming conventions for the agent config
    @property
    def id(self) -> str:
        if self.depth is None:
            return self.algorithm
        return f"{self.algorithm}-{self.heuristic}-d{self.depth}"

    # prepares decision function depending on agent config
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

# helper class to store info about one move
@dataclass(frozen=True)
class Decision:
    ply: int
    seat: int
    move: int
    elapsed_ns: int
    score: int | None
    stats: SearchStats | None

# helper class to store info about a completed game
@dataclass(frozen=True)
class GameResult:
    winner: int
    decisions: tuple[Decision, ...]

# core function to implement running one game
def play_game(opening: Opening, player_one: Callable[[Game], Choice], player_two: Callable[[Game], Choice]) -> GameResult:
    # rebuild the starting board
    game = replay_opening(opening.moves)

    players = {1: player_one, 2: player_two}
    decisions = []

    # continue while the game isnt over
    while not game.over:

        # find whos turn it is and what moves they can do
        seat = game.current_player
        legal_moves = game.legal_moves()

        # give agent copy to board to inspect
        snapshot = game.copy()

        # time agents decision to make the next move
        started = perf_counter_ns()
        choice = players[seat](snapshot)
        elapsed = perf_counter_ns() - started
        if type(choice.move) is not int or choice.move not in legal_moves:
            raise ValueError(f"{opening.id}: seat {seat} chose {choice.move!r} at ply {game.turn + 1}")

        # apply and record move
        if game.play(choice.move, logs=False) != MoveResult.SUCCESS:
            raise RuntimeError(f"{opening.id}: engine rejected legal column {choice.move}")
        decisions.append(Decision(game.turn, seat, choice.move, elapsed, choice.score, choice.stats))
    return GameResult(game.winner, tuple(decisions))

# helper class to describe one scheduled game
@dataclass(frozen=True)
class Match:
    opening: Opening
    leg: int
    first: Agent
    second: Agent

    # makes a name for match
    @property
    def matchup(self):
        return "__".join(sorted((self.first.id, self.second.id)))

    # uses name to make id for match
    @property
    def id(self):
        return f"{self.matchup}__{self.opening.id}__{self.leg}"

    # gives match a repeatable seed for the agent
    def seed_for(self, agent: Agent, seed: int):
        if agent.algorithm != "random":
            return None
        # both seats get the same starting random stream in this opening pair
        key = json.dumps([seed, self.matchup, self.opening.id, agent.id]).encode("utf-8")
        return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")

# create scheduling for matches
def schedule(openings: list[Opening], agents: list[Agent]):

    # first checks if there are two different agents
    if len(agents) < 2 or len({agent.id for agent in agents}) != len(agents):
        raise ValueError("Need at least two agents with distinct IDs")

    # makes all combinations with given agents and creates matches
    for first, second in combinations(agents, 2):
        for opening in openings:
            yield Match(opening, 1, first, second)
            yield Match(opening, 2, second, first)

# helper to save csv file
def write_rows(path: Path, rows: list[dict]) -> None:
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

# helper for game recording
def build_game_record(seat_1: str, seat_2: str, moves: list[int], opening: list[int] | tuple[int, ...] = ()) -> dict:
    return {"seat_1": seat_1, "seat_2": seat_2, "opening": list(opening), "moves": moves}

# runs the scheduled games using other funcs made here
def run_tournament(openings_path: Path, agents: list[Agent], seed: int, output: Path, limit: int | None = None, record_every: int | none = None) -> int:
    if record_every is not None and record_every < 1:
        raise ValueError("record_every must be a positive integer")
    
    recordings_dir = Path("results") / "recordings"
    if record_every is not None:
        recordings_dir.mkdir(parents=True, exist_ok=True)

    # loads openings and makes schedule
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

    # makes new output dir and new dict to store run details
    output.mkdir(parents=True, exist_ok=False)
    manifest = {
        "status": "running", "seed": seed, "limit": limit,
        "revision": current_revision(), "tracked_changes": dirty,
        "python": platform.python_version(), "machine": platform.platform(),
        "opening_sha256": hashlib.sha256(openings_file).hexdigest(),
        "agents": [{"id": agent.id, **asdict(agent)} for agent in agents],
        "expected_games": len(matches),
    }

    # helper func to write tournament run info to json file
    def save_status():
        temporary = output / "run.json.tmp"
        temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        temporary.replace(output / "run.json")

    save_status()
    (output / "openings.json").write_bytes(openings_file)
    games, decisions = [], []
    try:
        # play every scheduled match
        match_index = 0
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
            # records game every record_every matches
            if record_every is not None and match_index % record_every == 0:
                record = build_game_record(
                    seat_1=match.first.id,
                    seat_2=match.second.id,
                    opening=match.opening.moves,
                    moves=[decision.move for decision in result.decisions],
                )
                (recordings_dir / f"{match.id}.json").write_text(
                    json.dumps(record, indent=2) + "\n", encoding="utf-8"
                )
                match_index += 1

        # at end of games, saves info
        write_rows(output / "games.csv", games)
        write_rows(output / "decisions.csv", decisions)
    except Exception as error:
        manifest.update(status="failed", error=f"{match.id}: {error}")
        save_status()
        raise RuntimeError(manifest["error"]) from error
    manifest.update(status="complete", games=len(games), decisions=len(decisions))
    save_status()
    return len(games)

# reads cli options, sets agents, and runs tournament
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
    parser.add_argument("--record-every", type=int)
    args = parser.parse_args()

    if args.compare == "heuristics":
        agents = [Agent("alpha-beta", args.depth, h) for h in ("basic", "threat-aware")]
    elif args.compare == "depths":
        agents = [Agent("alpha-beta", depth, args.heuristic) for depth in (args.depth, args.other_depth)]
    else:
        agents = [Agent("random"), Agent("rule-based"), Agent("minimax", args.depth),
                  Agent("alpha-beta", args.depth)]
    try:
        count = run_tournament(args.openings, agents, args.seed, args.output_dir, args.limit, record_every=args.record_every)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"Saved {count} games to {args.output_dir}")


if __name__ == "__main__":
    main()
