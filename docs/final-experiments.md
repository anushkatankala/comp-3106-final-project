# Final Connect Four experiments

These experiments follow the [proposal's validation plan](proposal/project_proposal.tex).
The round robin measures complete games, the matched search benchmark measures
the cost of pruning, and the tactical benchmark checks immediate decisions.

## Setup and commands

Run these commands from the repository root with Python 3.10 or newer. The
tournament and tactical scripts require fresh output directories. Use fresh
paths for earlier results you want to retain, including the search CSVs.
Run timing experiments one at a time so they do not compete for CPU time.

```powershell
python -B -m unittest discover -s tests
New-Item -ItemType Directory -Path results -Force
python -B -m experiments.benchmark_search --depths 1 2 3 4 --repeats 2 --output results/search-smoke.csv

python -B -m experiments.tournament --depth 3 --seed 3106 --output-dir results/final-round-robin
python -B -m experiments.analyze_tournament --run-dir results/final-round-robin --output results/final-round-robin/summary.csv

python -B -m experiments.tournament --compare heuristics --depth 3 --seed 3106 --output-dir results/final-heuristics
python -B -m experiments.analyze_tournament --run-dir results/final-heuristics --output results/final-heuristics/summary.csv

# Use a new output directory for the depth-4 heuristic rerun.
python -B -m experiments.tournament --compare heuristics --depth 4 --seed 3106 --openings experiments/data/openings-v1.json --output-dir results/rerun-heuristics-d4
python -B -m experiments.analyze_tournament --run-dir results/rerun-heuristics-d4 --output results/rerun-heuristics-d4/summary.csv

python -B -m experiments.tournament --compare depths --depth 2 --other-depth 4 --heuristic basic --seed 3106 --output-dir results/final-depths
python -B -m experiments.analyze_tournament --run-dir results/final-depths --output results/final-depths/summary.csv

python -B -m experiments.tactical_benchmark --depth 3 --output-dir results/final-tactics
python -B -m experiments.benchmark_search --openings experiments/data/openings-v1.json --depths 1 2 3 4 --repeats 5 --output results/final-search.csv
```

- **Round robin:** four agents, six matchups, 100 openings, and two seats per
  opening. Expect 1,200 games and 200 games per matchup. Both searches use the
  basic heuristic at depth 3.
- **Heuristic comparison:** 200 games of basic vs. threat-aware alpha-beta at
  depth 3.
- **Depth-4 heuristic comparison:** 200 more games of basic vs. threat-aware
  alpha-beta, using the same 100 openings with seats swapped.
- **Depth comparison:** 200 games of basic alpha-beta at depth 2 vs. depth 4.
- **Tactics:** 12 immediate-win cases and 12 required blocks, each scored for
  both baselines and four depth-3 search configurations.
- **Matched search:** 106 positions (six built-in plus 100 saved openings),
  four depths, two heuristics, and five repeats. Expect 4,240 matched pairs
  and 8,480 timed decisions. The benchmark checks move and score agreement
  and that alpha-beta visits at most as many nodes as minimax.

The analyzer checks the expected schedule and replays saved decisions to verify
game outcomes. A tournament score rate gives one point for a win and half a
point for a draw. For the search benchmark, node reduction is
`(minimax nodes - alpha-beta nodes) / minimax nodes` and times are median elapsed
milliseconds per decision. Timing repeats are measurements on the same boards.

## Run details and round-robin results

The runs used Python 3.12.6 on Windows 11 at revision
`749c25c4395c6971c245bf2a9a54e85ac9ce8d25`. The tournament manifests record
seed 3106 and no tracked source changes. All 57 unit tests passed before
the runs. The six-board search smoke test completed with 192 timed decisions
and no move or score mismatches.

The analyzer verified all 1,200 round-robin games. Counts below are wins,
losses, and draws from the perspective of the agent named first.

| Matchup | Wins | Losses | Draws |
| --- | ---: | ---: | ---: |
| Rule-based vs. random | 198 | 1 | 1 |
| Minimax vs. random | 200 | 0 | 0 |
| Alpha-beta vs. random | 199 | 1 | 0 |
| Minimax vs. rule-based | 183 | 12 | 5 |
| Alpha-beta vs. rule-based | 183 | 12 | 5 |
| Alpha-beta vs. minimax | 97 | 97 | 6 |

The five-opening pilot correctly showed that the rule-based agent generally
outplayed random and the depth-3 searches generally outplayed both baselines.
The full run showed exceptions. In particular, the rule-based agent won 12
games against each search agent and drew five. The runner derives the random
stream from the matchup as well as the seed and opening, so random faced
minimax and alpha-beta with different streams. Use the matched search data to
compare those two algorithms directly.

Raw games and decisions, the run settings, and the replayed summary are in
[`results/final-round-robin/`](../results/final-round-robin/).

## Heuristic choice at depth 3

In the 200-game alpha-beta comparison, threat-aware beat basic 104 times,
lost 88 times, and drew eight times. Its score rate was 54%, and its median
decision took 9.92 ms compared with 4.93 ms for basic. This is a modest
playing advantage on the chosen openings at about twice the median
decision time in this matchup. See the [heuristic summary](../results/final-heuristics/summary.csv).

## Basic versus threat-aware at depth 4

The depth-4 matchup is part of the [expanded comparisons](expanded-comparisons.md).
Both agents used alpha-beta and played both sides of the same 100 openings as
the depth-3 matchup. The analyzer verified all 200 games in each run. The
[depth-4 manifest](../results/expanded-comparisons/heuristics-d4/run.json)
records revision `53ab15d`, Python 3.12.10, and tracked changes in the report
files, as described in the expanded comparison run notes.

| Depth | Threat-aware wins | Basic wins | Draws | Threat-aware score rate | Threat-aware median ms | Basic median ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 104 | 88 | 8 | 54.00% | 9.92 | 4.93 |
| 4 | 88 | 91 | 21 | 49.25% | 31.71 | 15.73 |

Threat-aware led at depth 3 and trailed by three wins at depth 4. For each
opening, award one point per win and half a point per draw over the two
games. At depth 3, threat-aware led on 27 openings, basic led on 18, and
55 were even. At depth 4, threat-aware led on 22, basic led on 25, and
53 were even. Threat-aware's median decision took about twice as long as
basic's within each matchup. The runs used different recorded environments,
so their absolute timings are not a controlled comparison across depths.

Threat-aware's score rate fell 4.75 percentage points from depth 3 to
depth 4. An exploratory paired bootstrap gave an approximate 95% interval
of −13.5 to +4.0 percentage points for that change. To calculate it,
resample 100 opening IDs with replacement 20,000 times (seed 3106),
keeping both games and both depths together for each selected opening.
Calculate the depth-4 minus depth-3 score rate for each resample and take
the 2.5th and 97.5th percentiles. The interval includes zero. The edge
seen at depth 3 did not repeat in the depth-4 sample, and these games
leave room for uncertainty about how the edge changes with depth.

See the [depth-3 heuristic results](../results/final-heuristics/summary.csv)
and [depth-4 heuristic results](../results/expanded-comparisons/heuristics-d4/summary.csv).

## Depth 2 versus depth 4

Depth 4 won 94 games, lost 93, and drew 13 against depth 2 with the basic
heuristic. That's a one-win difference over 200 games. Its median decision
took 14.87 ms versus 1.52 ms for depth 2, about 9.8 times as long. This
matchup shows a clear time cost and an almost even game result for these
openings and this heuristic. See the [depth summary](../results/final-depths/summary.csv).

## Tactical results and example

The rule-based agent got all 12 immediate wins and all 12 required blocks.
Each depth-3 search configuration took 9 of 12 immediate wins and blocked
12 of 12 threats. Random scored 18.1% on wins and 32.1% on blocks. Its
score is the average probability of choosing an acceptable column uniformly
from the legal moves, so it does not depend on one set of random draws.
See the [144 tactical decisions](../results/final-tactics/tactics.csv).

### Successful block: rule-based prevents an immediate loss

In case `block-1-1`, Player 1 (`X`) is the rule-based agent and is about
to move. Columns are numbered from 0 on the left.

```text
0123456
.......
.......
.......
..X....
OXXX.O.
XXOO.OO
```

Player 2 (`O`) could drop in column 4 to complete four along the bottom
row. Rule-based chose column 4, filling that gap with an `X`. Replaying the
move confirmed that Player 2 had no immediate winning drop afterward.
To reconstruct the position, replay
`1, 3, 1, 2, 3, 5, 2, 5, 2, 6, 0, 0` from an empty board.
See [case `block-1-1`](../results/final-tactics/tactics.csv).

### Missed block: random loses on the next drop

In round-robin game `random__rule-based__open-001__1`, Player 1 (`X`,
random) faced this board before drop 9. The position replays from
`0, 0, 4, 3, 6, 3, 0, 3`, including the opening.

```text
0123456
.......
.......
.......
X..O...
O..O...
X..OX.X
```

Trying each legal drop on a copy confirmed that column 3 was the only move
that would prevent a win on the next turn. Random chose column 4 instead.
Player 2 (`O`, rule-based) played column 3 on drop 10 and won vertically.
Replaying column 3 for Player 1 prevented that immediate win.
See [drops 9 and 10 in the recorded game](../results/final-round-robin/decisions.csv).

### A tactical miss that still forces a win

In case `win-1-2`, Player 1 (`X`) is about to move. The board is shown from
top to bottom with zero-based column labels:

```text
0123456
.......
.......
.......
..XO..X
.OOO..X
.OOXX.X
```

Column 5 completes the bottom row and column 6 completes a vertical line.
The search agents selected column 4 instead, leaving both wins available on
the following turn. I replayed all seven opponent replies. A reply in 5
leaves 6 open as a win, a reply in 6 leaves 5 open, and the other replies leave
both. An immediate win and this forced win receive the same terminal score,
so the center-first move order breaks the tie. The tactical benchmark counts
column 4 as a miss because it measures whether the agent wins on this drop.

## Matched minimax and alpha-beta search

The [search CSV](../results/final-search.csv) contains 8,480 timed decisions.
I checked all 4,240 pairs by position, depth, heuristic, and repetition.
Every pair agreed on the move and score, and alpha-beta never examined more
nodes. Node counts below are totals across the positions and repetitions
for each setting. Times are medians per decision.

| Heuristic | Depth | Minimax nodes | Alpha-beta nodes | Fewer nodes | Minimax ms | Alpha-beta ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Basic | 1 | 4,215 | 4,215 | 0.0% | 0.470 | 0.473 |
| Basic | 2 | 29,820 | 14,620 | 51.0% | 3.612 | 1.589 |
| Basic | 3 | 207,285 | 61,115 | 70.5% | 25.892 | 6.867 |
| Basic | 4 | 1,431,570 | 181,770 | 87.3% | 185.869 | 19.391 |
| Threat-aware | 1 | 4,215 | 4,215 | 0.0% | 0.930 | 0.924 |
| Threat-aware | 2 | 29,820 | 15,240 | 48.9% | 6.864 | 2.891 |
| Threat-aware | 3 | 207,285 | 69,410 | 66.5% | 48.926 | 14.493 |
| Threat-aware | 4 | 1,431,570 | 213,055 | 85.1% | 354.793 | 37.672 |

At depth 1, both searches examined the same number of positions, and their
times were nearly identical. The measured benefit grew with depth. At depth 4
with the basic heuristic, alpha-beta visited about one eighth as many nodes
and reduced median decision time from 185.9 ms to 19.4 ms. Threat-aware
evaluations took longer on the same depth settings. For plain minimax the
node totals were the same across heuristics, which helps separate the extra
evaluation cost from differences in how much of the tree gets searched.

These results apply to the saved boards, move order, search depths, and
heuristic weights used here. Swapping roles helps control for opening
advantage, but the two games from one opening are related. Timing values
describe this run and can change with hardware and system load.
