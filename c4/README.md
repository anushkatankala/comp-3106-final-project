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

## Game engine contract

- `board[row][column]` has six rows and seven columns. Row 0 is the
  bottom, and columns are numbered 0 through 6 from left to right.
  A cell is 0 when empty, 1 for player 1, or 2 for player 2.
- Player 1 starts. A successful drop fills the lowest empty cell in its
  column and increments `turn` once, including on the move that ends
  the game. `current_player` follows turn parity even after the game ends.
  `whose_turn()` returns that player's display name. Use `winner` to
  identify who won.
- `play(column)` returns `MoveResult.SUCCESS` on a successful drop.
  During an active game it returns `INVALID_COLUMN` for anything other
  than integer columns 0 through 6 (booleans are rejected), and
  `COLUMN_FULL` for an already filled column. Once the game ends,
  every attempted drop returns `GAME_OVER`. Rejected moves leave the
  state unchanged. Pass `logs=False` to suppress messages.
- A line of four or more matching discs ends the game and sets
  `winner` to that player's ID. A full board with no winner is a draw
  (`over` is true and `winner` is 0). A win on the last drop still counts
  as a win. In an unfinished game, `over` is false and `winner` is 0.
- `legal_moves()` lists columns that can accept a drop, or returns an
  empty list once the game ends. `copy()` gives you an independent game
  you can play on. Build positions through `play()` so the board, turn,
  and outcome stay in sync.

## Baseline agents

`random_move(game, rng=None)` chooses uniformly from the legal columns.
Pass a seeded `random.Random` instance for repeatable choices.

`rule_based_move(game)` takes an immediate win if it can, then tries to
block an immediate opponent win, then prefers the center. It uses column
order `3, 2, 4, 1, 5, 0, 6` to break ties at every step. If the opponent
can win in two different columns, blocking one can still leave the other open.
Both agents return a column without playing it, or `None` once the game ends.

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

The benchmark runs both searches on the same six boards. It checks that the moves and scores match and saves one CSV row per timed decision. `nodes_visited` includes the starting board and every board the search looks at. A cutoff means a position had at least one reply left that the search could skip. The timer covers the search call itself.

## Interactive demo

From the repository root, run `python -B demo.py`. You can play against any
agent, compare searches on the same board, replay tournament games, or view
the saved summaries. See the [live demo guide](../docs/demo-guide.md) for
shortcuts and a suggested presentation order.

## Tournament and evaluation

Run these commands from the repository root. Each run directory must be new.
The first two commands run a five-opening pilot and verify the saved games.

```powershell
python -B -m experiments.tournament --limit 5 --output-dir results/pilot
python -B -m experiments.analyze_tournament --run-dir results/pilot --output results/pilot/summary.csv
python -B -m experiments.tournament --output-dir results/round-robin-v1
python -B -m experiments.tactical_benchmark --output-dir results/tactics-v1
python -B -m experiments.benchmark_search --openings experiments/data/openings-v1.json --output search-full.csv
```

The round robin uses all 100 frozen openings by default. Each pair of agents
plays both seats from each opening, for 1,200 games across four agents. The
default search depth is 3 with the basic heuristic. Use `--compare heuristics`
to match basic and threat-aware alpha-beta at the same `--depth`. Use
`--compare depths --depth 2 --other-depth 4 --heuristic basic` to change only
depth. Give each supplemental run its own output directory.

Each tournament writes `games.csv`, `decisions.csv`, `run.json`, and an exact
copy of the opening file. The analyzer checks the schedule, replays every
move, and reports wins, losses, draws, and the score rate (one point per win,
half per draw). The CSV summary also includes results by seat and median
decision time. Tactical evaluation reports success separately for wins and
blocks. The random agent's tactical score is its exact probability of
choosing an acceptable column under uniform play.

## To-Do:
- More testing
- Add graphical display
- Optimize the code (it's rather botched together)

Maybe try rewriting this in C++? Either as a python library or as a standalone program. Either way, it will improve performance when we need to simulate hundreds of games.
