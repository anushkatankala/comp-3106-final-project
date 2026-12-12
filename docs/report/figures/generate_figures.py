"""Generate the report's diagrams from the project engine and tactical data."""

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from c4 import Game

OUTPUT = Path(__file__).resolve().parent


def tactical_board():
    data = json.loads((ROOT / "experiments/data/tactics-v1.json").read_text(encoding="utf-8"))
    case = next(case for case in data["cases"] if case["id"] == "win-1-2")
    game = Game()
    for col in case["moves"]:
        game.play(col, logs=False)
    fig, ax = plt.subplots(figsize=(4.5, 3.5))
    ax.set_aspect("equal")
    ax.set_xlim(-0.6, 6.6)
    ax.set_ylim(-0.6, 5.9)
    ax.set_xticks(range(7), labels=range(7))
    ax.xaxis.tick_top()
    ax.set_yticks([])
    ax.tick_params(length=0, pad=5)
    for spine in ax.spines.values():
        spine.set_visible(False)
    colours = {0: "#ffffff", 1: "#306ba1", 2: "#e4a340"}
    for row in range(6):
        for col in range(7):
            player = game.board[row][col]
            ax.add_patch(Circle((col, row), 0.40, facecolor=colours[player], edgecolor="#475569"))
            if player:
                ax.text(col, row, "X" if player == 1 else "O", ha="center", va="center",
                        fontsize=10, color="white" if player == 1 else "black")
    fig.tight_layout(pad=0.2)
    fig.savefig(OUTPUT / "tactical_position.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    tactical_board()
