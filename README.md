# Comparing AI agents in Connect 4

This COMP 3106 project compares four agents on the same Connect 4 engine:
random, rule-based, minimax, and alpha-beta. The experiments measure playing
strength, tactical decisions, positions examined, and decision time.

## Get started

Use Python 3.10 or newer. No third-party packages are required. On Linux
or MacOS, Tkinter may not be installed alongside Python, and
installation will depend on your package manager. Run these commands
from the repository root:

```text
python -B play.py
python -B replay_gui.py --game-id random__rule-based__open-001__1
python -B -m unittest discover -s tests
```

`play.py` starts a two-player game in the terminal. Take turns choosing a
column from 0 to 6.

`replay_gui.py` opens a recorded game in a Tkinter window. Use the left and
right arrow keys to step through its moves.

## Where to look next

- [Engine and agent documentation](c4/README.md) for the game rules, API,
  search settings, and experiment commands.
- [Experiment results and reproducibility instructions](docs/final-experiments.md)
  for the tournament, search benchmark, and tactical examples.
- [Project proposal](docs/proposal/project_proposal.pdf) for the research
  questions and validation plan.
