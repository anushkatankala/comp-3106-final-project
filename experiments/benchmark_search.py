"""Run both searches on the same set of boards."""

import argparse
import csv
import json
import platform
import subprocess
from dataclasses import asdict, dataclass, fields
from itertools import product
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from c4 import Game, MoveResult
from c4.evaluation import COLUMNS, ROWS
from c4.search import search_alpha_beta, search_minimax
from experiments.positions import load_openings


@dataclass(frozen=True)

# class to recreate a board
class Position:
    name: str # id
    moves: tuple[int, ...] # moves to reach this board
    tactical_moves: tuple[int, ...] = () # cols correct for an example

    # method to build a board
    def replay(self) -> Game:
        # make an empty game
        game = Game()

        # apply the stored moves
        for column in self.moves:
            if game.play(column, logs=False) != MoveResult.SUCCESS:
                raise ValueError(f"{self.name}: invalid move in pilot sequence")

        # checks if game is going and gets legal moves
        legal_moves = game.legal_moves()
        if game.over or any(move not in legal_moves for move in self.tactical_moves):
            raise ValueError(f"{self.name}: expected a live position and legal tactical moves")
        return game

# 6 boards the benchmark will replay
# makes it possible to run the same search settings on the same boards again
POSITIONS = (
    Position("empty", ()),
    Position("midgame", (3, 2, 4, 3, 2, 4, 0, 2, 5, 6)),
    Position("player_two_win", (0, 6, 0, 6, 1, 6, 2), (6,)),
    Position("must_block", (1, 0, 1, 0, 2, 0), (0,)),
    Position("horizon_block", (5, 0, 5, 0, 4, 1, 5), (5,)),
    Position(
        "late_game",
        (
            6, 6, 5, 5, 3, 0, 3, 5, 2, 2, 6, 4, 6, 5, 5, 5, 6, 3, 1,
            0, 0, 3, 2, 4, 1, 6, 2, 3, 3, 2, 4, 2, 4, 4, 4, 1, 0,
        ),
    ),
)

# what is being compared
SEARCHES = {"minimax": search_minimax, "alpha-beta": search_alpha_beta}
HEURISTICS = ("basic", "threat-aware")

# class to get result from one search decision
@dataclass(frozen=True)
class Measurement:
    position_id: str
    opening: str
    player: int
    depth: int
    heuristic: str
    repetition: int
    algorithm: str
    move: int
    score: int
    nodes_visited: int
    terminal_leaves: int
    heuristic_leaves: int
    cutoffs: int
    elapsed_ns: int
    tactical_correct: bool | None
    python_version: str
    revision: str

# if we wanna know what git commit this is from, for extra info
def current_revision() -> str:
    """Get the commit ID so we know which version produced the CSV."""
    try:
        revision = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return revision.stdout.strip()

# function to run the experiment
def run_benchmark(depths: list[int], repeats: int, positions=POSITIONS) -> list[Measurement]:
    rows = []
    python_version = platform.python_version()
    revision = current_revision()

    # sets up each board
    for position in positions:
        game = position.replay()
        legal_moves = game.legal_moves()
        opening = json.dumps(position.moves)

        # tries each heuristic and depth
        for heuristic, depth in product(HEURISTICS, depths):
            # warm up both before starting the timer
            for search in SEARCHES.values():
                search(game, depth=depth, heuristic=heuristic)

            order = tuple(SEARCHES)
            for repetition in range(1, repeats + 1):
                # swap which search goes first each run
                names = order if repetition % 2 else order[::-1]
                pair = {}
                for name in names:
                    search = SEARCHES[name]

                    # timing for each decision
                    started = perf_counter_ns()
                    result = search(game, depth=depth, heuristic=heuristic)
                    elapsed_ns = perf_counter_ns() - started


                    # check result and create a row
                    move = result.move
                    if move is None or move not in legal_moves:
                        raise RuntimeError(f"{name} returned an illegal move on {position.name}")
                    correct = move in position.tactical_moves if position.tactical_moves else None
                    pair[name] = Measurement(
                        position_id=position.name,
                        opening=opening,
                        player=game.current_player,
                        depth=depth,
                        heuristic=heuristic,
                        repetition=repetition,
                        algorithm=name,
                        move=move,
                        score=result.score,
                        nodes_visited=result.stats.nodes_visited,
                        terminal_leaves=result.stats.terminal_leaves,
                        heuristic_leaves=result.stats.heuristic_leaves,
                        cutoffs=result.stats.cutoffs,
                        elapsed_ns=elapsed_ns,
                        tactical_correct=correct,
                        python_version=python_version,
                        revision=revision,
                    )

                # check for search mismatches
                plain, pruned = pair["minimax"], pair["alpha-beta"]
                if (plain.move, plain.score) != (pruned.move, pruned.score):
                    raise RuntimeError(f"Search mismatch at {position.name}, {heuristic=}, {depth=}")
                if pruned.nodes_visited > plain.nodes_visited:
                    raise RuntimeError(f"Unexpected node count at {position.name}, {heuristic=}, {depth=}")
                rows.extend(pair.values())
    return rows

# saves results from experiment
def write_csv(output: Path, rows: list[Measurement]) -> None:
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[field.name for field in fields(Measurement)])
        writer.writeheader()
        writer.writerows(asdict(row) for row in rows)

# displays comparisons
def print_summary(rows: list[Measurement], depths: list[int]) -> None:
    for heuristic in HEURISTICS:
        for depth in depths:
            sample = [row for row in rows if row.depth == depth and row.heuristic == heuristic]
            plain = [row for row in sample if row.algorithm == "minimax"]
            pruned = [row for row in sample if row.algorithm == "alpha-beta"]
            plain_nodes = sum(row.nodes_visited for row in plain)
            pruned_nodes = sum(row.nodes_visited for row in pruned)
            reduction = (plain_nodes - pruned_nodes) / plain_nodes
            plain_ms = median(row.elapsed_ns for row in plain) / 1_000_000
            pruned_ms = median(row.elapsed_ns for row in pruned) / 1_000_000
            print(
                f"{heuristic} depth {depth} | {reduction:.1%} fewer node visits | "
                f"median minimax {plain_ms:.3f} ms, alpha-beta {pruned_ms:.3f} ms"
            )

# reads terminal options, runs the functions we made above
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depths", nargs="+", type=int, default=[1, 2, 3, 4])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("search-pilot.csv"))
    parser.add_argument("--openings", type=Path, help="Include the frozen opening set in the comparison")
    args = parser.parse_args()
    if any(not 1 <= depth <= ROWS * COLUMNS for depth in args.depths):
        parser.error(f"depths must be between 1 and {ROWS * COLUMNS}")
    if len(set(args.depths)) != len(args.depths):
        parser.error("depths must be distinct")
    if args.repeats < 1:
        parser.error("repeats must be positive")

    positions = POSITIONS
    if args.openings is not None:
        positions += tuple(Position(row.id, row.moves) for row in load_openings(args.openings))
    rows = run_benchmark(args.depths, args.repeats, positions)
    write_csv(args.output, rows)
    print_summary(rows, args.depths)
    print(f"Wrote {len(rows)} decisions across {len(positions)} positions to {args.output}")


if __name__ == "__main__":
    main()
