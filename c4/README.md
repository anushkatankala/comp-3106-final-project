# Connect Four engine

From the project root, run `python play.py` for a two-player terminal game.
Enter column numbers 0 through 6. The engine stores six rows of seven cells;
row 0 is the bottom. Cells contain 0 (empty), 1 (player one), or 2 (player two).

```python
from c4 import Game, MoveResult

game = Game(p1="Alice", p2="Bob")
result = game.play(3, logs=False)
assert result == MoveResult.SUCCESS
game.print_board(blank="_", char1="X", char2="O")
```

`turn` counts successful moves. `over` indicates a completed game and `winner`
is 0 for no winner or 1/2 for the winning player. `whose_turn()` returns a
player name based on turn parity; use `winner` to identify the winner after a
game. `legal_moves()` returns available columns, or an empty list after the
game ends. `copy()` makes an independent copy for simulation.

`play` returns `SUCCESS`, `COLUMN_FULL`, `INVALID_COLUMN`, or `GAME_OVER` from
`MoveResult`. Invalid plays do not advance the turn. Its column argument is
expected to be an integer. `logs=False` suppresses game messages.

The baseline agents are in `c4.agents`. The random agent accepts an optional
random generator to make its choices reproducible:

```python
import random
from c4.agents import random_move

rng = random.Random(3106)
column = random_move(game, rng=rng)
```

The rule-based agent prefers an immediate win, then a block, then the centre.
Neither agent applies its chosen move. Both return `None` for a finished game.

Run the standard-library test suite from the project root:

```text
python -m unittest discover -s tests -v
```

Minimax, alpha-beta, heuristics, and the tournament framework remain planned.
Benchmark search before deciding whether optimization or a C++ rewrite is needed;
a graphical display is a possible future improvement.
