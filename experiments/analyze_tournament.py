"""Verify tournament records and summarize completed matchups."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from c4 import MoveResult
from experiments.positions import load_openings, replay_opening
from experiments.tournament import Agent, schedule, write_rows

# func to read csv and return as list of dicts
def read_rows(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))

# opens a completed run
def analyze(run_dir: Path) -> list[dict]:

    # reads the run json and saves tournament settings and status
    manifest = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if manifest["status"] != "complete":
        raise ValueError("Only completed runs can be summarized")

    # checks opening file
    openings_path = run_dir / "openings.json"
    opening_bytes = openings_path.read_bytes()
    # Git may change line endings on checkout. Accept either representation
    # while still checking the complete opening file against the saved hash.
    lf_bytes = opening_bytes.replace(b"\r\n", b"\n")
    candidates = (opening_bytes, lf_bytes, lf_bytes.replace(b"\n", b"\r\n"))
    hashes = {hashlib.sha256(data).hexdigest() for data in candidates}
    if manifest["opening_sha256"] not in hashes:
        raise ValueError("Opening file does not match the run manifest")

    # loads and validates openings
    openings = load_openings(openings_path)[:manifest["limit"]]

    # rebuild expected schedule
    agents = [Agent(row["algorithm"], row["depth"], row["heuristic"]) for row in manifest["agents"]]
    expected = {match.id: match for match in schedule(openings, agents)}

    # read csv files
    games = read_rows(run_dir / "games.csv")
    decisions = read_rows(run_dir / "decisions.csv")
    if len(games) != len(expected) or len(games) != manifest["games"]:
        raise ValueError("Missing or extra games")
    if len(decisions) != manifest["decisions"]:
        raise ValueError("Decision count does not match the manifest")

    # group decisions by game
    by_game = defaultdict(list)
    for decision in decisions:
        by_game[decision["game_id"]].append(decision)
    if set(by_game) != set(expected):
        raise ValueError("Decisions are missing or refer to unknown games")

    # prep counters and timing lists
    counts = defaultdict(Counter)
    timings = defaultdict(list)
    seen = set()

    # check each game against schedule
    for row in games:
        game_id = row["game_id"]
        if game_id in seen or game_id not in expected:
            raise ValueError(f"Duplicate or unknown game: {game_id}")
        seen.add(game_id)

        # look up expected match
        match = expected[game_id]

        # compare saved info
        if (row["seat_1"], row["seat_2"], row["opening_id"], int(row["leg"]), row["matchup"]) != (
            match.first.id, match.second.id, match.opening.id, match.leg, match.matchup,
        ):
            raise ValueError(f"Schedule does not match game: {game_id}")

        # rebuild opening
        game = replay_opening(match.opening.moves)
        if int(row["next_seat"]) != game.current_player:
            raise ValueError(f"Opening turn does not match game: {game_id}")
        seats = {1: match.first.id, 2: match.second.id}
        if len(by_game[game_id]) != int(row["decisions"]):
            raise ValueError(f"Wrong decision count: {game_id}")

        # replay every recorded decision
        for decision in sorted(by_game[game_id], key=lambda item: int(item["ply"])):
            seat = game.current_player
            if (int(decision["ply"]), int(decision["seat"]), decision["agent"]) != (
                game.turn + 1, seat, seats[seat],
            ):
                raise ValueError(f"Invalid decision order or agent: {game_id}")
            if game.play(int(decision["move"]), logs=False) != MoveResult.SUCCESS:
                raise ValueError(f"Illegal recorded move: {game_id}")
            elapsed = int(decision["elapsed_ns"])
            if elapsed < 0:
                raise ValueError(f"Negative decision time: {game_id}")
            timings[(match.matchup, seats[seat])].append(elapsed)

        # check winner
        if not game.over or int(row["winner_seat"]) != game.winner or row["winner_agent"] != seats.get(game.winner, ""):
            raise ValueError(f"Recorded winner does not match replay: {game_id}")

        # count wins, losses, and draws
        for seat, agent in seats.items():
            outcome = "draws" if game.winner == 0 else "wins" if game.winner == seat else "losses"
            counts[(match.matchup, agent)][outcome] += 1
            counts[(match.matchup, agent)][f"seat_{seat}_{outcome}"] += 1

    # build a summary row
    summary = []
    for (matchup, agent), outcomes in sorted(counts.items()):
        wins, losses, draws = (outcomes[key] for key in ("wins", "losses", "draws"))
        total = wins + losses + draws
        elapsed = timings[(matchup, agent)]
        summary.append({
            "matchup": matchup, "agent": agent, "games": total,
            "wins": wins, "losses": losses, "draws": draws,
            "win_rate": wins / total, "score_rate": (wins + 0.5 * draws) / total,
            **{f"seat_{seat}_{outcome}": outcomes[f"seat_{seat}_{outcome}"]
               for seat in (1, 2) for outcome in ("wins", "losses", "draws")},
            "timed_decisions": len(elapsed),
            "median_ms": median(elapsed) / 1_000_000 if elapsed else None,
        })
    return summary

# run analysis from the terminal
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rows = analyze(args.run_dir)
    if args.output is not None:
        write_rows(args.output, rows)
    for row in rows:
        print(f"{row['matchup']} | {row['agent']}: "
              f"{row['wins']} W / {row['losses']} L / {row['draws']} D | "
              f"score {row['score_rate']:.1%}")


if __name__ == "__main__":
    main()
