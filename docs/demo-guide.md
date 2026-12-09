# Live Connect Four demo

From the repository root, run `python -B demo.py` for the menu. The shortcuts
below go directly to a scene. The demo uses the regular game engine and agents
with Python 3.10 or newer. No extra packages are required. Enter `q` to return
to the menu or exit a shortcut. Agent turns pause before the disc is dropped
so you can explain the decision.

## Eight-minute run sheet

**0:00–0:45 — Set the context.** Show the board columns 0–6. Introduce random
and rule-based as the baselines and minimax and alpha-beta as the search
agents. The question is how much stronger those methods play and how much
work they do to choose a move.

**0:45–2:30 — Play a tactical position, then change the starting board.**

```powershell
python -B demo.py play --position block-1-1 --agent rule-based --side 2
python -B demo.py play --moves "3, 1, 4" --agent alpha-beta --depth 2 --heuristic threat-aware --side 1
```

In the first scene, ask which drop stops Player 2's immediate win. The
rule-based agent plays Player 1 and reports why it chose column 4. Press
Enter to apply the drop, then let a human choose the reply. In the second
scene, let someone change the setup columns. The demo displays the moves it
replayed and the player to move. Each live answer comes from the selected
agent on the resulting board.

**2:30–4:15 — Compare the same board under two settings.** Run the pruning
example, then pick one of the other comparisons if time allows.

```powershell
python -B demo.py compare --position empty --change algorithm --depth 3 --heuristic basic
python -B demo.py compare --position open-004 --change depth --depth 2 --other-depth 3
python -B demo.py compare --position open-001 --change heuristic --depth 3
```

On the empty board, both algorithms choose column 3 with score +14.
Minimax visits 400 positions and alpha-beta visits 76, including the root.
On `open-004`, basic alpha-beta changes its choice from column 0 at depth 2
to column 2 at depth 3. On `open-001`, basic picks column 3 and threat-aware
picks column 4 at the same depth. These decisions are computed live. Timing
in the demo is per decision and can vary.

**4:15–5:30 — Replay a game ending.** Each replay shows the original
agent assignments and recorded drops. Use the draw if you have time for
another ending.

```powershell
python -B demo.py replay --game random__rule-based__open-001__1 --last 2
python -B demo.py replay --game random__rule-based__open-094__2 --last 1
```

In the first replay, pause on the board before drop 9. Random plays column 4
instead of blocking column 3. Rule-based wins vertically on the next drop.
In the draw replay, column 0 is the last space. Filling it ends the game
without four in a row.

**5:30–7:00 — Connect the live example to the experiment.**

```powershell
python -B demo.py summary --run round-robin
python -B demo.py summary --run heuristics-depth3
python -B demo.py summary --run heuristics-depth4
```

The round robin had 1,200 games and 200 per matchup. Threat-aware had a
depth-3 edge but came close to even at depth 4. It took about twice as long
per median decision in both matchups. Use the saved results when making
claims about playing strength or timing across many games.

**7:00–8:00 — Leave room for a TA-selected board or a restart.** Use
`python -B demo.py positions` to list the saved IDs. For a quick example
where Player 2 moves next, use `win-2-1` with the human as Player 1.
The rule-based agent can take an immediate win on its first turn.

## Questions to rehearse

- **How do depth and the heuristic interact?** Depth counts disc drops.
  Search scores an unfinished board at the depth limit using the chosen
  heuristic. It uses the actual outcome if the game has ended.
- **Why can alpha-beta search fewer boards and still choose the same move?**
  It skips replies once their values can no longer improve the decision
  against a known alternative. The live comparison holds the board, depth,
  heuristic, and move order fixed.
- **Why swap roles on the same opening?** A starting board can favor one
  player. Swapping roles gives each agent a turn with each assignment.
- **Why does a later forced win count as a tactical miss?** That benchmark
  asks for a win on the current drop. In `win-1-2`, depth-3 search picks
  column 4 and still forces a win, while columns 5 and 6 win immediately.

See the [experiment settings and results](final-experiments.md) and the
[proposal](proposal/project_proposal.pdf) for the evidence behind these examples.
The demo's eight minutes are followed by up to five minutes of questions.
