"""Compare minimax and alpha-beta on fixed, replayable pilot positions."""

import argparse
import csv
import json
import platform
import subprocess
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from c4 import Game, MoveResult
from c4.evaluation import COLUMNS, ROWS
from c4.search import search_alpha_beta, search_minimax


@dataclass(frozen=True)
class Position:
    name: str
    moves: tuple[int, ...]
    tactical_moves: tuple[int, ...] = ()

    def replay(self) -> Game:
        game = Game()
        for column in self.moves:
            if game.play(column, logs=False) != MoveResult.SUCCESS:
                raise ValueError(f"{self.name}: invalid move in pilot sequence")
        if game.over or any(move not in game.legal_moves() for move in self.tactical_moves):
            raise ValueError(f"{self.name}: expected a live position and legal tactical moves")
        return game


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
SEARCHES = {"minimax": search_minimax, "alpha-beta": search_alpha_beta}
HEURISTICS = ("basic", "threat-aware")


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


def current_revision() -> str:
    """Record the source revision when the benchmark runs in a Git checkout."""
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


def run_benchmark(depths: list[int], repeats: int) -> list[Measurement]:
    rows = []
    python_version = platform.python_version()
    revision = current_revision()
    for position in POSITIONS:
        game = position.replay()
        legal_moves = game.legal_moves()
        opening = json.dumps(position.moves)
        for heuristic in HEURISTICS:
            for depth in depths:
                for search in SEARCHES.values():
                    search(game, depth=depth, heuristic=heuristic)

                for repetition in range(1, repeats + 1):
                    order = tuple(SEARCHES)
                    if repetition % 2 == 0:
                        order = order[::-1]
                    pair = {}
                    for name in order:
                        search = SEARCHES[name]
                        started = perf_counter_ns()
                        result = search(game, depth=depth, heuristic=heuristic)
                        elapsed_ns = perf_counter_ns() - started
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

                    plain, pruned = pair["minimax"], pair["alpha-beta"]
                    if (plain.move, plain.score) != (pruned.move, pruned.score):
                        raise RuntimeError(f"Search mismatch at {position.name}, {heuristic=}, {depth=}")
                    if pruned.nodes_visited > plain.nodes_visited:
                        raise RuntimeError(f"Unexpected node count at {position.name}, {heuristic=}, {depth=}")
                    rows.extend(pair.values())
    return rows


def write_csv(output: Path, rows: list[Measurement]) -> None:
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[field.name for field in fields(Measurement)])
        writer.writeheader()
        writer.writerows(asdict(row) for row in rows)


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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depths", nargs="+", type=int, default=[1, 2, 3, 4])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("search-pilot.csv"))
    args = parser.parse_args()
    if any(not 1 <= depth <= ROWS * COLUMNS for depth in args.depths):
        parser.error(f"depths must be between 1 and {ROWS * COLUMNS}")
    if len(set(args.depths)) != len(args.depths):
        parser.error("depths must be distinct")
    if args.repeats < 1:
        parser.error("repeats must be positive")

    rows = run_benchmark(args.depths, args.repeats)
    write_csv(args.output, rows)
    print_summary(rows, args.depths)
    print(f"Wrote {len(rows)} decisions across {len(POSITIONS)} positions to {args.output}")


if __name__ == "__main__":
    main()
