# Expanded heuristic and depth comparisons

Each matchup uses alpha-beta, the 100 saved openings, and two games per opening with seats swapped. The 16 comparisons contain 3,200 games. The original depth-3 heuristic and basic depth-2 versus depth-4 runs are reused from `results/final-heuristics` and `results/final-depths`.

Each row reports outcomes from the named agent’s perspective. Score rate awards one point per win and half per draw. Times are medians per decision within that matchup.

## Basic versus threat-aware at the same depth

| Depth | Threat-aware wins | Losses | Draws | Score rate | Threat-aware median (ms) | Basic median (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 143 | 52 | 5 | 72.75% | 0.830 | 0.423 |
| 2 | 108 | 77 | 15 | 57.75% | 3.071 | 1.604 |
| 3 | 104 | 88 | 8 | 54.00% | 9.917 | 4.934 |
| 4 | 88 | 91 | 21 | 49.25% | 31.706 | 15.734 |

## Higher versus lower depth using the same heuristic

| Heuristic | Depths (higher vs. lower) | Higher-depth wins | Losses | Draws | Score rate | Higher median (ms) | Lower median (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| basic | 2 vs. 1 | 163 | 34 | 3 | 82.25% | 1.378 | 0.414 |
| basic | 3 vs. 1 | 161 | 38 | 1 | 80.75% | 6.349 | 0.433 |
| basic | 4 vs. 1 | 168 | 27 | 5 | 85.25% | 15.386 | 0.419 |
| basic | 3 vs. 2 | 89 | 95 | 16 | 48.50% | 5.080 | 1.303 |
| basic | 4 vs. 2 | 94 | 93 | 13 | 50.25% | 14.871 | 1.518 |
| basic | 4 vs. 3 | 130 | 48 | 22 | 70.50% | 13.835 | 5.742 |
| threat-aware | 2 vs. 1 | 143 | 43 | 14 | 75.00% | 2.837 | 0.850 |
| threat-aware | 3 vs. 1 | 129 | 51 | 20 | 69.50% | 11.584 | 0.831 |
| threat-aware | 4 vs. 1 | 146 | 46 | 8 | 75.00% | 33.008 | 0.867 |
| threat-aware | 3 vs. 2 | 118 | 70 | 12 | 62.00% | 10.616 | 2.707 |
| threat-aware | 4 vs. 2 | 113 | 76 | 11 | 59.25% | 27.588 | 2.537 |
| threat-aware | 4 vs. 3 | 125 | 56 | 19 | 67.25% | 26.797 | 10.762 |

## Run details and limits

The 14 new matchups were run sequentially at revision `53ab15d`, with seed 3106 and Python 3.12.10. Their manifests report tracked changes because the report source and PDF had uncommitted edits; the engine, agents, evaluation, search, and experiment scripts matched that revision. The original two comparisons used revision `749c25c`, Python 3.12.6, and a different recorded Windows environment. Medians from different matchups and runs reflect their different game positions and execution conditions and should not be treated as a controlled hardware comparison.

The tournament analyzer replayed all 3,200 games and validated the schedules and outcomes. The two games from each opening are paired. The 100 openings are a fixed sample, so results do not establish performance across all possible positions.
