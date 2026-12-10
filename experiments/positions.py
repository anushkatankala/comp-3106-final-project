"""Generate and replay the tournament's starting boards."""

import argparse
import json
import platform
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from random import Random

from c4 import Game, MoveResult
from c4.evaluation import COLUMNS

DATA = Path(__file__).with_name("data")
OPENINGS = DATA / "openings-v1.json"

# class to store info for opening, an id and columns to replay
@dataclass(frozen=True)
class Opening:
    id: str
    moves: tuple[int, ...]

# rebuilds a board
def replay_opening(moves) -> Game:
    game = Game()

    # goes thru stored moves one by one
    for column in moves:

        # is move valid?
        if type(column) is not int or not 0 <= column < COLUMNS:
            raise ValueError(f"Invalid opening column: {column!r}")

        # play move, if it didnt work it was illegal
        if game.play(column, logs=False) != MoveResult.SUCCESS:
            raise ValueError(f"Illegal drop in opening: {moves}")

    # reject the opening if the game already ended
    if game.over:
        raise ValueError(f"Opening already ended the game: {moves}")
    return game

# helper func to find duplicate board states
def board_key(game: Game):
    board = tuple(tuple(row) for row in game.board)
    mirror = tuple(row[::-1] for row in board)
    # keep one orientation for checking duplicates, but save the actual moves
    return min(board, mirror), game.current_player

# makes 100 random openings
def generate_openings(seed: int) -> list[Opening]:
    rng = Random(seed)
    seen = set()
    openings = []

    # diff opening lengths
    for length in (4, 5, 6, 7):
        accepted = 0

        # allows up to 2k candidate attempts per length
        for _ in range(2000):

            # candidate starts with empty game and empty move list
            game = Game()
            moves = []

            # get legal cols, randomly choose one, play, save info
            for _ in range(length):
                column = rng.choice(game.legal_moves())
                game.play(column, logs=False)
                moves.append(column)
                if game.over:
                    break

            # reject if this candidate ended the game or if duplicate
            if game.over:
                continue
            key = board_key(game)
            if key in seen:
                continue

            # save accepted opening
            seen.add(key)
            openings.append(Opening(f"open-{len(openings) + 1:03}", tuple(moves)))
            accepted += 1
            if accepted == 25:
                break
        else:
            raise RuntimeError(f"Could not generate 25 openings of length {length}")
    return openings

# helper to read and check json
def load_openings(path: Path) -> list[Opening]:

    # reads info from json
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["version"] != 1:
        raise ValueError("Unsupported opening file version")

    # sets each json entry to opening object
    openings = [Opening(row["id"], tuple(row["moves"])) for row in data["openings"]]

    # checks for length distribution, want even split
    if Counter(len(row.moves) for row in openings) != {4: 25, 5: 25, 6: 25, 7: 25}:
        raise ValueError("Expected 25 openings at each length from 4 to 7")

    if len({row.id for row in openings}) != len(openings):
        raise ValueError("Repeated opening ID")

    # replay and check boards
    keys = {board_key(replay_opening(row.moves)) for row in openings}
    if len(keys) != len(openings):
        raise ValueError("Repeated or mirrored opening")
    return openings


def main():

    # gets info from user
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=3106)
    parser.add_argument("--output", type=Path, default=OPENINGS)
    args = parser.parse_args()

    # generate set
    openings = generate_openings(args.seed)
    data = {
        "version": 1,
        "seed": args.seed,
        "python": platform.python_version(),
        "sampling": "25 each at 4, 5, 6, 7 plies; uniform legal drops; reject terminal boards and mirrors",
        "openings": [{"id": row.id, "moves": row.moves} for row in openings],
    }

    # write file
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
    print(f"Saved {len(load_openings(args.output))} openings to {args.output}")


if __name__ == "__main__":
    main()
