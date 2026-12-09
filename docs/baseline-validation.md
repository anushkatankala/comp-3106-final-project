# Baseline agent validation

The random agent should choose a legal column, and the rule-based agent should
take an immediate win, block an opponent's immediate win, or prefer the center,
in that order. This check covers those policies first, then uses the experiment
scripts to see how the agents behave on saved positions and in complete games.

## 1. Check the code with unit tests

From the repository root, run:

```powershell
python -B -m unittest tests.test_agents -v
python -B -m unittest discover -s tests
```

- **Baseline tests: 10 passed.** They check that random choices stay within the
  legal columns, that the supplied random generator controls the choice, and
  that equal seeds produce equal streams. They also check wins and blocks for
  both player IDs, center preference, tie-breaking, and unchanged input state.
- **Full suite: 57 passed.** This also exercises the game engine, search,
  evaluation, saved positions, and tournament code.

The baseline tests passed on the previous agent implementation and again as
part of the full suite after the rule-based agent switched to the shared
winning-column helper. The rule-based choice also matched before and after
that change on all 100 saved openings and all 24 tactical positions.

## 2. Check the tournament from start to finish

Use new output directories if rerunning these commands. The runner expects its
output directory to be new.

```powershell
python -B -m experiments.tournament --limit 5 --depth 3 --seed 3106 --output-dir results/baseline-pilot
python -B -m experiments.analyze_tournament --run-dir results/baseline-pilot --output results/baseline-pilot/summary.csv
```

The run used four agents, five openings, and both player assignments for
each opening. That gives six matchups with ten games each. Both search agents
used the basic heuristic at depth 3. The analyzer accepted all 60 games after
checking the schedule and replaying the saved moves and outcomes.

- The rule-based agent won all ten of its games against random.
- Minimax and alpha-beta each won all ten of their games against each baseline.
- In the head-to-head matchup, minimax and alpha-beta each won five games.
  There were no draws anywhere in the pilot.

These are results from five openings. The pilot shows that the workflow
produces usable results. Use the full opening set for the proposal's final
tournament. Use the matched search benchmark to measure the effect of pruning
on node counts and decision time.

## 3. Check immediate winning and blocking decisions

```powershell
python -B -m experiments.tactical_benchmark --depth 3 --output-dir results/baseline-tactics
```

The benchmark uses 12 immediate-win positions and 12 required-block positions.
It scores each decision against the acceptable columns saved with the case.

- **Random:** 18.1% expected success on wins and 32.1% on blocks. For each
  case, the script divides the number of acceptable columns by the number of
  legal columns, then averages those probabilities within the category.
- **Rule-based:** 12 of 12 immediate wins and 12 of 12 required blocks.
- **Minimax and alpha-beta, with either heuristic at depth 3:** 9 of 12
  immediate wins and 12 of 12 required blocks for each configuration.

The four search configurations missed the same immediate wins (`win-1-2`,
`win-2-3`, and `win-1-6`). I replayed their chosen moves and checked the
remaining two plies with minimax. In all three cases, the opponent's position
scored as a forced loss within that horizon. The current search gives an
immediate win and a later forced win the same terminal score, so move order
can break the tie in favor of the later win. The tactical benchmark correctly
makes that a miss for the specific question it asks: did the agent win on
this drop?

## Run details

These runs used Python 3.12.6 and the local `engine-contract` working tree based
on `6bfb289`, with the baseline agent changes present. The pilot manifest flags
the tracked changes. The commands above generate the raw games, decisions,
settings, and analysis in `results/baseline-pilot/` and the per-position
tactical results in `results/baseline-tactics/tactics.csv`. Timing measurements
can vary between runs.
