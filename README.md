# Comparing AI agents in Connect 4

This COMP 3106 project compares four agents on the same Connect 4 engine:
random, rule-based, minimax, and alpha-beta. The experiments measure playing
strength, tactical decisions, positions examined, and decision time.

## Get started

Use Python 3.10 or newer. No third-party packages are required. Run these
commands from the repository root:

```text
python -B -m unittest discover -s tests
python -B replay_gui.py --game-id random__rule-based__open-001__1
```

The replay viewer uses Tkinter to show a recorded tournament game. Press the
left and right arrow keys to step backward and forward through the moves.

## Where to look next

- [Engine and agent documentation](c4/README.md) for the game rules, API,
  search settings, and experiment commands.
- [Experiment results and reproducibility instructions](docs/final-experiments.md)
  for the tournament, search benchmark, and tactical examples.
- [Project proposal](docs/proposal/project_proposal.pdf) for the research
  questions and validation plan.
