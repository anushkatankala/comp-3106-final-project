# C4

This currently has just one class, `Game`, which models a connect 4 match. It has 5 interesting fields:

- `p1` and `p2`, the names of the players.
- `over` a boolean that's true if the game is finished.
- `winner` a number, 0 when there is no winner, or the number of the winning player.
- `turn` the number turn that it is, starting at 0.

And 3 interesting methods:

- `print_board()` which is self explanatory.
- `play(col)` which makes a play on the given column for the player whose turn it is.
- `Game(empty_tile, p1_tile, p2_tile)` the constructor which uses the provided characters in `print_board()`, or the defaults if nothing is specified.

To use the `Game` class outside of the `c4` package, use `from c4 import Game`. See `play.py` in the project root for an interactive example. Run it from the project root with `python play.py`.

## To-Do:
- More testing
- Add graphical display
- Optimize the code (it's rather botched together)

Maybe try rewriting this in C++? Either as a python library or as a standalone program. Either way, it will improve performance when we need to simulate hundreds of games.
