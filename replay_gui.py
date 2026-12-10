"""Minimal Connect Four replay viewer for recorded match JSON files."""
#Use with python replay_gui.py <path-to-json-file-containing-recording>

import argparse
import json
import tkinter as tk
from pathlib import Path

from c4 import Game, MoveResult


def load_recording(path: Path) -> tuple[str, str, list[int], list[int]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    seat_1 = data.get("seat_1", "Player 1")
    seat_2 = data.get("seat_2", "Player 2")
    opening = list(data.get("opening", []))
    moves = list(data.get("moves", []))
    return seat_1, seat_2, opening, moves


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

    def __init__(self, root: tk.Tk, path: Path) -> None:
        self.root = root
        self.seat_1, self.seat_2, self.opening, self.moves = load_recording(path)
        self.all_moves = [*self.opening, *self.moves]
        self.states = build_states(self.seat_1, self.seat_2, self.opening, self.moves)
        self.index = 0

        self.root.title(f"Connect 4 Replay — {path.name}")
        self.root.resizable(False, False)

        self.header = tk.Label(root, font=("sans-serif", 11, "bold"), pady=6)
        self.header.pack()

        width = 7 * self.CELL
        height = 6 * self.CELL
        self.canvas = tk.Canvas(root, width=width, height=height, bg="#1d4ed8", highlightthickness=0)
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
            # row 0 is the bottom in c4.Game, so flip vertically for screen coordinates
            screen_row = 5 - row
            for col in range(7):
                x0 = col * self.CELL + self.PAD
                y0 = screen_row * self.CELL + self.PAD
                x1 = (col + 1) * self.CELL - self.PAD
                y1 = (row_y := screen_row + 1) * self.CELL - self.PAD

                piece = state.board[row][col]
                color = "#f8fafc" if piece == 0 else ("#ef4444" if piece == 1 else "#facc15")
                self.canvas.create_oval(x0, y0, x1, y1, fill=color, outline="#1e3a8a", width=2)

        total = len(self.states) - 1
        opening_len = len(self.opening)
        if self.index == 0:
            detail = "Start of game"
        else:
            last_col = self.all_moves[self.index - 1]
            mover = self.seat_1 if self.index % 2 == 1 else self.seat_2
            phase = "opening" if self.index <= opening_len else "move"
            detail = f"Last ({phase}): {mover} -> col {last_col}"

        if state.over:
            if state.winner == 0:
                outcome = " | Result: Draw"
            else:
                winner_name = self.seat_1 if state.winner == 1 else self.seat_2
                outcome = f" | Winner: {winner_name}"
        else:
            outcome = ""

        self.status.config(text=f"Ply {self.index}/{total} — {detail}{outcome}   [← / → to step]")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path, help="Path to a recorded match JSON file")
    args = parser.parse_args()

    root = tk.Tk()
    ReplayViewer(root, args.recording)
    root.mainloop()


if __name__ == "__main__":
    main()
