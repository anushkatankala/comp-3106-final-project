"""Connect Four replay viewer for JSON recordings or tournament CSVs.

python replay_gui.py --game-id <game_id> --games results/<name>/games.csv --decisions results/<name>/decisions.csv --openings results/<name>/openings.json

Example command:
python replay_gui.py --game-id random__rule-based__open-001__1 --games results/final-round-robin/games.csv --decisions results/final-round-robin/decisions.csv --openings results/final-round-robin/openings.json
"""

import argparse
import csv
import json
import tkinter as tk
from pathlib import Path

from c4 import Game, MoveResult

def load_from_json(path: Path) -> tuple[str, str, list[int], list[int]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    seat_1 = data.get("seat_1", "Player 1")
    seat_2 = data.get("seat_2", "Player 2")
    opening = list(data.get("opening", []))
    moves = list(data.get("moves", []))
    return seat_1, seat_2, opening, moves

def load_from_tournament_csvs(
    game_id: str,
    games_path: Path,
    decisions_path: Path,
    openings_path: Path,
) -> tuple[str, str, list[int], list[int]]:
    with games_path.open(newline="", encoding="utf-8") as handle:
        game_row = next((row for row in csv.DictReader(handle) if row["game_id"] == game_id), None)
    if game_row is None:
        raise ValueError(f"Game ID {game_id!r} not found in {games_path}")

    openings_data = json.loads(openings_path.read_text(encoding="utf-8"))
    opening_entry = next(
        (item for item in openings_data.get("openings", []) if item["id"] == game_row["opening_id"]),
        None,
    )
    opening = list(opening_entry["moves"]) if opening_entry is not None else []

    with decisions_path.open(newline="", encoding="utf-8") as handle:
        game_decisions = [
            row for row in csv.DictReader(handle) if row["game_id"] == game_id
        ]
    game_decisions.sort(key=lambda row: int(row["ply"]))
    moves = [int(row["move"]) for row in game_decisions]

    return game_row["seat_1"], game_row["seat_2"], opening, moves

def build_states(seat_1: str, seat_2: str, opening: list[int], moves: list[int]) -> list[Game]:
    """Precompute every board state from ply 0 through the end of the game."""
    game = Game(p1=seat_1, p2=seat_2)
    states = [game.copy()]

    for col in [*opening, *moves]:
        if game.play(col, logs=False) != MoveResult.SUCCESS:
            raise ValueError(f"Illegal move {col} at turn {game.turn}")
        states.append(game.copy())

    return states

class ReplayViewer:
    CELL = 80
    PAD = 12

    def __init__(
        self,
        root: tk.Tk,
        title: str,
        seat_1: str,
        seat_2: str,
        opening: list[int],
        moves: list[int],
    ) -> None:
        self.root = root
        self.seat_1 = seat_1
        self.seat_2 = seat_2
        self.opening = opening
        self.moves = moves
        self.all_moves = [*self.opening, *self.moves]
        self.states = build_states(self.seat_1, self.seat_2, self.opening, self.moves)
        self.index = 0

        self.root.title(f"Connect 4 Replay — {title}")
        self.root.resizable(False, False)

        self.header = tk.Label(root, font=("sans-serif", 11, "bold"), pady=6)
        self.header.pack()

        width = 7 * self.CELL
        height = 6 * self.CELL
        self.canvas = tk.Canvas(
            root,
            width=width,
            height=height,
            bg="#1d4ed8",
            highlightthickness=4,
            highlightbackground="#64748b",
        )
        self.canvas.pack(padx=10)

        self.status = tk.Label(root, font=("sans-serif", 10), pady=6)
        self.status.pack()

        root.bind("<Left>", lambda _: self.step(-1))
        root.bind("<Right>", lambda _: self.step(1))
        root.bind("<Home>", lambda _: self.jump(0))
        root.bind("<End>", lambda _: self.jump(len(self.states) - 1))

        self.render()

    def step(self, delta: int) -> None:
        self.jump(self.index + delta)

    def jump(self, target: int) -> None:
        clamped = max(0, min(len(self.states) - 1, target))
        if clamped != self.index:
            self.index = clamped
            self.render()

    def render(self) -> None:
        state = self.states[self.index]
        self.header.config(text=f"Red (P1): {self.seat_1}   vs   Yellow (P2): {self.seat_2}")

        self.canvas.delete("all")
        for row in range(6):
            screen_row = 5 - row
            for col in range(7):
                x0 = col * self.CELL + self.PAD
                y0 = screen_row * self.CELL + self.PAD
                x1 = (col + 1) * self.CELL - self.PAD
                y1 = (screen_row + 1) * self.CELL - self.PAD

                piece = state.board[row][col]
                color = "#f8fafc" if piece == 0 else ("#ef4444" if piece == 1 else "#facc15")
                self.canvas.create_oval(x0, y0, x1, y1, fill=color, outline="#1e3a8a", width=2)

        total = len(self.states) - 1
        opening_len = len(self.opening)
        agents_started = self.index >= opening_len and opening_len > 0

        # Border color signals whether opening moves are still playing or agents have taken over
        if opening_len == 0:
            self.canvas.config(highlightbackground="#10b981")
            phase_tag = "[NO OPENING — AGENTS PLAYING]"
        elif self.index < opening_len:
            self.canvas.config(highlightbackground="#94a3b8")
            phase_tag = f"[OPENING {self.index}/{opening_len}]"
        elif self.index == opening_len:
            self.canvas.config(highlightbackground="#f59e0b")
            phase_tag = "[OPENING DONE — AGENTS TAKE OVER NEXT]"
        else:
            self.canvas.config(highlightbackground="#10b981")
            phase_tag = "[AGENTS ACTIVE]"

        if self.index == 0:
            detail = "Start of game"
        else:
            last_col = self.all_moves[self.index - 1]
            mover = self.seat_1 if self.index % 2 == 1 else self.seat_2
            source = "opening" if self.index <= opening_len else "agent"
            detail = f"Last ({source}): {mover} -> col {last_col}"

        if state.over:
            if state.winner == 0:
                outcome = " | Result: Draw"
            else:
                winner_name = self.seat_1 if state.winner == 1 else self.seat_2
                outcome = f" | Winner: {winner_name}"
        else:
            outcome = ""

        _ = agents_started
        self.status.config(
            text=f"{phase_tag}  Ply {self.index}/{total} — {detail}{outcome}   [← / → to step]"
        )

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path, nargs="?", help="Path to a recorded match JSON file")
    parser.add_argument("--game-id", help="Game ID to load from tournament CSV files")
    parser.add_argument("--games", type=Path, default=Path("results/final-round-robin/games.csv"))
    parser.add_argument("--decisions", type=Path, default=Path("results/final-round-robin/decisions.csv"))
    parser.add_argument("--openings", type=Path, default=Path("results/final-round-robin/openings.json"))
    args = parser.parse_args()

    if args.game_id:
        seat_1, seat_2, opening, moves = load_from_tournament_csvs(
            args.game_id, args.games, args.decisions, args.openings
        )
        title = args.game_id
    elif args.recording:
        seat_1, seat_2, opening, moves = load_from_json(args.recording)
        title = args.recording.name
    else:
        parser.error("Provide either a JSON recording path or --game-id")

    root = tk.Tk()
    ReplayViewer(root, title, seat_1, seat_2, opening, moves)
    root.mainloop()

if __name__ == "__main__":
    main()