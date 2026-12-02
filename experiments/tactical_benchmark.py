"""Check whether an agent takes an immediate win or makes a required block."""

import argparse
import json
from collections import Counter
from pathlib import Path
from random import Random

from c4 import Game
from experiments.benchmark_search import POSITIONS
from experiments.positions import DATA, OPENINGS, board_key, load_openings, replay_opening
from experiments.tournament import Agent, write_rows

TACTICS = DATA / "tactics-v1.json"


def tactical_answer(game):
    wins, safe = [], []
    legal = game.legal_moves()
    for move in legal:
        child = game.copy()
        child.play(move, logs=False)
        if child.over:
            if child.winner == game.current_player:
                wins.append(move)
            else:
                safe.append(move)
            continue
        for reply in child.legal_moves():
            next_board = child.copy()
            next_board.play(reply, logs=False)
            if next_board.winner == child.current_player:
                break
        else:
            safe.append(move)
    if wins:
        return "win", wins
    if 0 < len(safe) < len(legal):
        return "block", safe
    return None, []


def generate_tactics(seed):
    rng = Random(seed)
    counts = Counter()
    seen = {board_key(position.replay()) for position in POSITIONS}
    seen.update(board_key(replay_opening(row.moves)) for row in load_openings(OPENINGS))
    cases = []
    for _ in range(10000):
        game = Game()
        moves = []
        for _ in range(rng.randint(6, 24)):
            move = rng.choice(game.legal_moves())
            game.play(move, logs=False)
            moves.append(move)
            if game.over:
                break
        if game.over or board_key(game) in seen:
            continue
        category, answer = tactical_answer(game)
        group = category, game.current_player
        if category is None or counts[group] == 6:
            continue
        counts[group] += 1
        seen.add(board_key(game))
        cases.append({
            "id": f"{category}-{game.current_player}-{counts[group]}",
            "moves": moves, "category": category, "acceptable": answer,
            "explanation": ("these drops win immediately" if category == "win"
                            else "these drops leave no immediate winning reply"),
        })
        if len(cases) == 24:
            return cases
    raise RuntimeError("Could not fill all tactical quotas")


def load_tactics(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["version"] != 1:
        raise ValueError("Unsupported tactics file version")
    seen_ids, seen_boards = set(), set()
    for case in data["cases"]:
        game = replay_opening(case["moves"])
        key = board_key(game)
        expected = case["category"], case["acceptable"]
        if case["id"] in seen_ids or key in seen_boards or tactical_answer(game) != expected:
            raise ValueError(f"Invalid or repeated tactical case: {case['id']}")
        seen_ids.add(case["id"])
        seen_boards.add(key)
        yield case, game


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--positions", type=Path, default=TACTICS)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--depth", type=int, choices=range(1, 43), default=3)
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--seed", type=int, default=3107)
    args = parser.parse_args()
    if args.generate:
        cases = generate_tactics(args.seed)
        with args.positions.open("x", encoding="utf-8") as handle:
            json.dump({"version": 1, "seed": args.seed, "cases": cases}, handle, indent=2)
            handle.write("\n")
        return
    if args.output_dir is None:
        parser.error("--output-dir is required for evaluation")

    agents = [Agent("random"), Agent("rule-based")]
    agents += [Agent(algorithm, args.depth, heuristic)
               for algorithm in ("minimax", "alpha-beta")
               for heuristic in ("basic", "threat-aware")]
    rows = []
    for case, game in load_tactics(args.positions):
        legal = game.legal_moves()
        for agent in agents:
            if agent.algorithm == "random":
                move = None
                success = len(case["acceptable"]) / len(legal)
            else:
                move = agent.bind(None)(game.copy()).move
                if type(move) is not int or move not in legal:
                    raise ValueError(f"{agent.id} chose {move!r} on {case['id']}")
                success = int(move in case["acceptable"])
            rows.append({
                "case_id": case["id"], "category": case["category"], "player": game.current_player,
                "moves": json.dumps(case["moves"]), "acceptable": json.dumps(case["acceptable"]),
                "agent": agent.id, "move": move, "success": success,
            })
    if not rows:
        raise ValueError("No tactical cases")
    args.output_dir.mkdir(parents=True, exist_ok=False)
    write_rows(args.output_dir / "tactics.csv", rows)
    for agent in agents:
        for category in ("win", "block"):
            scores = [row["success"] for row in rows
                      if row["agent"] == agent.id and row["category"] == category]
            if scores:
                print(f"{agent.id} {category}: {sum(scores) / len(scores):.1%} across {len(scores)} cases")


if __name__ == "__main__":
    main()
