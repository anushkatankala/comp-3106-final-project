# C4

`Game` models a Connect Four match. It exposes these fields:

- `p1` and `p2`, the names of the players.
- `over` a boolean that's true if the game is finished.
- `winner` a number, 0 when there is no winner, or the number of the winning player.
- `turn`, the number of successful moves, starting at 0.
- `current_player`, the numeric player ID derived from the turn count.

Common ways to use it:

- `Game(p1="MAX", p2="MIN")` takes two display names.
- `print_board(blank=" ", char1="X", char2="O")` controls the printed symbols.
- `play(col)` tries to drop the current player's disc in a column numbered 0–6.

To use the `Game` class outside of the `c4` package, use `from c4 import Game`. See `play.py` in the project root for an interactive example. Run it from the project root with `python play.py`.

## Search agents

Use Python 3.10 or newer. Both agents accept a depth and either the `basic`
or `threat-aware` heuristic. A depth of 2 includes the current player's move
and one opponent reply. The basic heuristic scores center discs and unblocked
lines of four. The threat-aware version also scores columns that can win
immediately and accounts for which player gets to move next.

```python
from c4 import Game
from c4.agents import alpha_beta_move
from c4.search import search_alpha_beta, search_minimax

game = Game()
plain = search_minimax(game, depth=2)
pruned = search_alpha_beta(game, depth=2)
assert (plain.move, plain.score) == (pruned.move, pruned.score) == (3, -3)
assert (plain.stats.nodes_visited, pruned.stats.nodes_visited) == (57, 21)

column = alpha_beta_move(game, depth=2, heuristic="threat-aware")
if column is not None:
    game.play(column)
```

`minimax_move` and `alpha_beta_move` return a column or `None` for a finished
game. The `search_*` functions also return the score from the starting
player's perspective and the search counts. On a finished board, the starting
player is defined by turn parity. The search functions leave the input board
available for the caller to play the chosen move.

Run the tests and a focused benchmark from the repository root:

```text
python -B -m unittest discover -s tests -v
python -B -m experiments.benchmark_search --depths 1 2 3 4 --repeats 5 --output search-pilot.csv
```

The benchmark replays six fixed positions, warms up both modes, and runs each
algorithm with both heuristics. It checks score and move agreement for every
pair and writes one CSV record per timed decision. A node visit counts each
state the recursive search enters, including the root and leaves. A cutoff
counts a node where search skipped at least one remaining child. Timing covers the
search call and varies across runs and machines. Here the positions are a
pilot set for comparing search behavior and testing a few tactical moves.

## To-Do:
- More testing
- Add graphical display
- Optimize the code (it's rather botched together)

Maybe try rewriting this in C++? Either as a python library or as a standalone program. Either way, it will improve performance when we need to simulate hundreds of games.
