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

# examines a board, determins if its a win case or a block case
def tactical_answer(game):
    # lists to save moves that win immediately and safe moves
    wins, safe = [], []
    legal = game.legal_moves()

    # for every legal move, copies board and plays move on the copy
    for move in legal:
        child = game.copy()
        child.play(move, logs=False)

        # check if move ends game
        if child.over:
            if child.winner == game.current_player:
                wins.append(move)
            else:
                safe.append(move)
            continue

        # if game still going, try every legal opponent reply
        for reply in child.legal_moves():
            next_board = child.copy()
            next_board.play(reply, logs=False)

            # if the opponent wins, that means the candidate move allowed a loss
            # stop looking for replies for this candidate
            if next_board.winner == child.current_player:
                break
        else:
            safe.append(move)

    # label an immediate win or required block, otherwise skip the board
    if wins:
        return "win", wins
    if 0 < len(safe) < len(legal):
        return "block", safe
    return None, []

# makes test positions
def generate_tactics(seed):

    # starts random generator with given seed and sets count to track info ab valid states
    rng = Random(seed)
    counts = Counter()

    # first accounts for fixed boards alr used and tournament opening boards, we want unique tests for this
    seen = {board_key(position.replay()) for position in POSITIONS}
    seen.update(board_key(replay_opening(row.moves)) for row in load_openings(OPENINGS))
    cases = []

    # tries up to 10k candidates
    for _ in range(10000):
        game = Game()
        moves = []

        # for each candidate, pick target length
        for _ in range(rng.randint(6, 24)):

            # pick random legal col, play it, save move
            move = rng.choice(game.legal_moves())
            game.play(move, logs=False)
            moves.append(move)
            if game.over:
                break

        # reject finished game or duplicate
        if game.over or board_key(game) in seen:
            continue

        # label candidate and save accepted case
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

# reads and checks saved cases
def load_tactics(path):

    # reads json file
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["version"] != 1:
        raise ValueError("Unsupported tactics file version")
    seen_ids, seen_boards = set(), set()

    # for each case, checks game
    for case in data["cases"]:
        game = replay_opening(case["moves"])
        key = board_key(game)
        expected = case["category"], case["acceptable"]

        # if duplicate or error
        if case["id"] in seen_ids or key in seen_boards or tactical_answer(game) != expected:
            raise ValueError(f"Invalid or repeated tactical case: {case['id']}")
        seen_ids.add(case["id"])
        seen_boards.add(key)
        yield case, game

# either generates cases or evaluates agents
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--positions", type=Path, default=TACTICS)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--depth", type=int, choices=range(1, 43), default=3)
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--seed", type=int, default=3107)
    args = parser.parse_args()

    # generate
    if args.generate:
        cases = generate_tactics(args.seed)
        with args.positions.open("x", encoding="utf-8") as handle:
            json.dump({"version": 1, "seed": args.seed, "cases": cases}, handle, indent=2)
            handle.write("\n")
        return
    if args.output_dir is None:
        parser.error("--output-dir is required for evaluation")

    # evaluating
    # builds agent configs
    agents = [Agent("random"), Agent("rule-based")]
    agents += [Agent(algorithm, args.depth, heuristic)
               for algorithm in ("minimax", "alpha-beta")
               for heuristic in ("basic", "threat-aware")]
    rows = []

    # checks each agent on each tactical case
    for case, game in load_tactics(args.positions):
        legal = game.legal_moves()
        for agent in agents:

            # for random, calculate the chance of picking an acceptable move
            if agent.algorithm == "random":
                move = None
                success = len(case["acceptable"]) / len(legal)
            else:
                # preps agent, gives copy of board and chosen column
                move = agent.bind(None)(game.copy()).move
                if type(move) is not int or move not in legal:
                    raise ValueError(f"{agent.id} chose {move!r} on {case['id']}")

                # if move is acceptable or not
                success = int(move in case["acceptable"])

            # saves info
            rows.append({
                "case_id": case["id"], "category": case["category"], "player": game.current_player,
                "moves": json.dumps(case["moves"]), "acceptable": json.dumps(case["acceptable"]),
                "agent": agent.id, "move": move, "success": success,
            })
    # check if resuls exist, cant write rows if there are none
    if not rows:
        raise ValueError("No tactical cases")

    # make output folder and run
    args.output_dir.mkdir(parents=True, exist_ok=False)
    write_rows(args.output_dir / "tactics.csv", rows)

    # print a summary
    for agent in agents:
        for category in ("win", "block"):
            scores = [row["success"] for row in rows
                      if row["agent"] == agent.id and row["category"] == category]
            if scores:
                print(f"{agent.id} {category}: {sum(scores) / len(scores):.1%} across {len(scores)} cases")


if __name__ == "__main__":
    main()
