"""Play Connect Four, compare agents live, or replay recorded games."""

import argparse
from dataclasses import dataclass
from pathlib import Path
from random import Random
from time import perf_counter_ns

from c4 import Game, MoveResult
from c4.agents import random_move, rule_based_decision
from c4.search import search_alpha_beta, search_minimax
from experiments.analyze_tournament import read_rows
from experiments.positions import OPENINGS, load_openings, replay_opening
from experiments.tactical_benchmark import TACTICS, load_tactics


SEARCHES = {"minimax": search_minimax, "alpha-beta": search_alpha_beta}
AGENTS = ("random", "rule-based", *SEARCHES)
HEURISTICS = ("basic", "threat-aware")
DEPTHS = (1, 2, 3, 4)
RESULTS = Path(__file__).resolve().parent / "results"
RUNS = {
    "round-robin": "final-round-robin",
    "heuristics-depth3": "final-heuristics",
    "heuristics-depth4": "final-heuristics-depth4",
    "depths": "final-depths",
}
DEFAULT_REPLAY = "random__rule-based__open-001__1"


class Back(Exception):
    """Return from the current menu action."""


@dataclass(frozen=True)
class Position:
    label: str
    moves: tuple[int, ...] = ()

    def new_game(self) -> Game:
        return replay_opening(self.moves)


@dataclass(frozen=True)
class AgentSettings:
    name: str
    depth: int = 3
    heuristic: str = "basic"
    seed: int | None = None

    def label(self) -> str:
        if self.name in SEARCHES:
            return f"{self.name}, depth {self.depth}, {self.heuristic}"
        if self.name == "random" and self.seed is not None:
            return f"random, seed {self.seed}"
        return self.name


@dataclass(frozen=True)
class RecordedDrop:
    ply: int
    player: int
    agent: str
    column: int


def select_position(name="empty", moves=None):
    if moves is not None:
        columns = tuple(int(item) for item in moves.replace(",", " ").split())
        position = Position("custom", columns)
    elif name == "empty":
        position = Position("empty")
    elif name.startswith("open-"):
        opening = next((row for row in load_openings(OPENINGS) if row.id == name), None)
        if opening is None:
            raise ValueError(f"Unknown opening: {name}")
        position = Position(name, opening.moves)
    elif name.startswith(("block-", "win-")):
        case = next((case for case, _ in load_tactics(TACTICS) if case["id"] == name), None)
        if case is None:
            raise ValueError(f"Unknown tactical position: {name}")
        position = Position(name, tuple(case["moves"]))
    else:
        raise ValueError(f"Unknown position: {name}. Use 'positions' to list saved IDs.")
    # replay the setup before asking anyone to play on it
    position.new_game()
    return position


def list_positions():
    print("Openings:", " ".join(row.id for row in load_openings(OPENINGS)))
    print("Tactics:", " ".join(case["id"] for case, _ in load_tactics(TACTICS)))


def show_position(position, game):
    print(f"Position: {position.label} | setup moves: {list(position.moves)}")
    show_board(game)


def show_board(game):
    print("0123456")
    game.print_board(blank=".")
    if not game.over:
        disc = "X" if game.current_player == 1 else "O"
        print(f"Player {game.current_player} ({disc}) to move | legal: {game.legal_moves()}")


def prompt(message):
    answer = input(message).strip()
    if answer.lower() == "q":
        raise Back
    return answer


def pick(label, choices, default=None):
    options = "/".join(str(choice) for choice in choices)
    hint = f" [{default}]" if default is not None else ""
    while True:
        answer = prompt(f"{label} ({options}){hint}: ")
        if not answer and default is not None:
            return default
        for choice in choices:
            if answer == str(choice):
                return choice
        print(f"Choose one of: {options}. Enter q to go back.")


def read_position():
    while True:
        name = prompt("Position ID [empty], custom, or list: ") or "empty"
        if name == "list":
            list_positions()
            continue
        moves = prompt("Setup columns, separated by spaces or commas: ") if name == "custom" else None
        try:
            return select_position(name, moves)
        except ValueError as error:
            print(f"Cannot start there: {error}")


def read_agent():
    name = pick("Agent", AGENTS, "alpha-beta")
    if name in SEARCHES:
        return AgentSettings(name, pick("Depth (drops)", DEPTHS, 3),
                             pick("Heuristic", HEURISTICS, "basic"))
    if name == "random":
        while True:
            seed = prompt("Random seed [leave blank for a fresh stream]: ")
            if not seed:
                break
            try:
                return AgentSettings(name, seed=int(seed))
            except ValueError:
                print("A seed should be a whole number.")
    return AgentSettings(name)


def explain_agent_move(game, settings, rng):
    if settings.name == "random":
        legal = game.legal_moves()
        move = random_move(game, rng)
        print(f"Random chose column {move} from {legal}.")
        return move
    if settings.name == "rule-based":
        move, reason = rule_based_decision(game)
        if reason is not None:
            print(f"Rule-based chose column {move}: {reason.value}.")
        return move
    result, elapsed = timed_search(game, settings)
    show_search(settings, result, elapsed)
    return result.move


def timed_search(game, settings):
    search = SEARCHES[settings.name]
    # time just the search, before printing or asking for another move
    started = perf_counter_ns()
    result = search(game, depth=settings.depth, heuristic=settings.heuristic)
    return result, (perf_counter_ns() - started) / 1_000_000


def show_search(settings, result, elapsed):
    stats = result.stats
    print(f"{settings.label()} chose column {result.move} | "
          f"score {result.score:+d} for the player to move")
    print(f"  {stats.nodes_visited} positions | {stats.cutoffs} pruning cutoffs | "
          f"{elapsed:.2f} ms (this decision)")


def human_turn(game):
    while True:
        answer = prompt("Drop a disc (0-6), or q to go back: ")
        try:
            column = int(answer)
        except ValueError:
            print("Enter a column number from 0 to 6.")
            continue
        result = game.play(column, logs=False)
        if result == MoveResult.SUCCESS:
            return
        if result == MoveResult.COLUMN_FULL:
            print(f"Column {column} is full. Your turn stays the same.")
        else:
            print("Enter a column number from 0 to 6.")


def outcome(game):
    return f"Player {game.winner} wins." if game.winner else "Draw."


def play(position, settings, side):
    while True:
        game = position.new_game()
        rng = Random(settings.seed)
        print(f"You are Player {side} | agent: {settings.label()}")
        show_position(position, game)
        while not game.over:
            if game.current_player == side:
                human_turn(game)
            else:
                move = explain_agent_move(game, settings, rng)
                if move not in game.legal_moves():
                    raise ValueError(f"{settings.name} returned an illegal move: {move}")
                prompt("Press Enter to apply the agent move (q to go back): ")
                game.play(move, logs=False)
            show_board(game)
        print(outcome(game))
        if pick("Restart with the same settings or go back", ("restart", "back"), "back") == "back":
            return


def compare(position, change, depth, heuristic, other_depth=4):
    if change == "algorithm":
        settings = (AgentSettings("minimax", depth, heuristic),
                    AgentSettings("alpha-beta", depth, heuristic))
    elif change == "depth":
        if depth == other_depth:
            raise ValueError("Choose two different depths.")
        settings = (AgentSettings("alpha-beta", depth, heuristic),
                    AgentSettings("alpha-beta", other_depth, heuristic))
    else:
        settings = tuple(AgentSettings("alpha-beta", depth, h) for h in HEURISTICS)
    game = position.new_game()
    show_position(position, game)
    # each search sees the same board, including the same player to move
    results = []
    for config in settings:
        result, elapsed = timed_search(game.copy(), config)
        show_search(config, result, elapsed)
        results.append(result)
    first, second = results
    if change == "algorithm":
        agreement = (first.move, first.score) == (second.move, second.score)
        print(f"Same move and score: {'yes' if agreement else 'no'}")
    else:
        print(f"Same chosen column: {'yes' if first.move == second.move else 'no'}")


def load_recorded_game(run, game_id):
    folder = RESULTS / RUNS[run]
    record = next((row for row in read_rows(folder / "games.csv")
                   if row["game_id"] == game_id), None)
    if record is None:
        raise ValueError(f"Game {game_id!r} was not found in {run}.")
    openings = {row.id: row for row in load_openings(folder / "openings.json")}
    opening = openings.get(record["opening_id"])
    if opening is None:
        raise ValueError(f"Missing opening for {game_id}.")
    rows = (row for row in read_rows(folder / "decisions.csv") if row["game_id"] == game_id)
    drops = tuple(sorted(
        (RecordedDrop(int(row["ply"]), int(row["seat"]), row["agent"], int(row["move"]))
         for row in rows), key=lambda drop: drop.ply))
    seats = (record["seat_1"], record["seat_2"])
    position = Position(opening.id, opening.moves)
    game = position.new_game()

    # check the recorded moves and result before showing them to the audience
    if len(drops) != int(record["decisions"]):
        raise ValueError(f"Decision count does not match for {game_id}.")
    for drop in drops:
        player = game.current_player
        if (drop.ply != game.turn + 1 or drop.player != player or drop.agent != seats[player - 1]
                or game.play(drop.column, logs=False) != MoveResult.SUCCESS):
            raise ValueError(f"Invalid recorded drop {drop.ply} for {game_id}.")
    if not game.over or game.winner != int(record["winner_seat"]):
        raise ValueError(f"The replay outcome does not match {game_id}.")
    return position, seats, drops


def replay(run, game_id, last=None):
    if last is not None and last < 1:
        raise ValueError("--last must be at least 1.")
    position, seats, drops = load_recorded_game(run, game_id)
    game = position.new_game()
    start = max(0, len(drops) - last) if last is not None else 0
    # rebuild the first part silently when we only want to see the ending
    for drop in drops[:start]:
        game.play(drop.column, logs=False)
    print(f"Recorded replay: {game_id} | opening: {position.label}")
    print(f"Player 1 (X): {seats[0]} | Player 2 (O): {seats[1]}")
    print(f"Showing recorded drops {drops[start].ply}-{drops[-1].ply}.")
    show_board(game)
    for drop in drops[start:]:
        prompt("Press Enter to show the next recorded move (q to go back): ")
        print(f"Drop {drop.ply}: {drop.agent} (Player {drop.player}) played column {drop.column}.")
        game.play(drop.column, logs=False)
        show_board(game)
    print(outcome(game))


def show_summary(run):
    print(f"Saved tournament summary: {run}")
    for row in read_rows(RESULTS / RUNS[run] / "summary.csv"):
        print(f"{row['matchup']} | {row['agent']}: {row['wins']} W / "
              f"{row['losses']} L / {row['draws']} D in {row['games']} games | "
              f"median decision {float(row['median_ms']):.2f} ms")


def compare_from_menu():
    position = read_position()
    change = pick("Change", ("algorithm", "depth", "heuristic"), "algorithm")
    depth = pick("Depth (drops)", DEPTHS, 3)
    heuristic = pick("Heuristic", HEURISTICS, "basic") if change != "heuristic" else "basic"
    other = pick("Other depth", tuple(d for d in DEPTHS if d != depth)) if change == "depth" else 4
    compare(position, change, depth, heuristic, other)


def menu():
    while True:
        try:
            action = pick("Connect Four demo", ("play", "compare", "replay", "summary", "positions"), "play")
        except Back:
            return
        try:
            if action == "play":
                position = read_position()
                settings = read_agent()
                side = pick("Your player number", (1, 2), 1)
                play(position, settings, side)
            elif action == "compare":
                compare_from_menu()
            elif action == "replay":
                run = pick("Recorded run", RUNS, "round-robin")
                hint = f" [{DEFAULT_REPLAY}]" if run == "round-robin" else ""
                game_id = prompt(f"Recorded game ID{hint}: ")
                if not game_id and run == "round-robin":
                    game_id = DEFAULT_REPLAY
                replay(run, game_id, last=2)
            elif action == "summary":
                show_summary(pick("Recorded run", RUNS, "round-robin"))
            else:
                list_positions()
        except Back:
            continue
        except (ValueError, OSError) as error:
            print(f"Could not start demo action: {error}")


def add_position_arguments(parser):
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--position", default="empty", help="empty or a saved opening/tactical ID")
    source.add_argument("--moves", help="custom opening, for example '3, 2, 4'")


def parser_for_demo():
    parser = argparse.ArgumentParser(description=__doc__, epilog="Run without arguments for the menu.")
    commands = parser.add_subparsers(dest="command")

    play_cmd = commands.add_parser("play", help="play a game against an agent")
    add_position_arguments(play_cmd)
    play_cmd.add_argument("--agent", choices=AGENTS, default="alpha-beta")
    play_cmd.add_argument("--depth", type=int, choices=DEPTHS, default=3)
    play_cmd.add_argument("--heuristic", choices=HEURISTICS, default="basic")
    play_cmd.add_argument("--side", type=int, choices=(1, 2), default=1, help="your player number")
    play_cmd.add_argument("--seed", type=int, help="repeatable choices for the random agent")

    compare_cmd = commands.add_parser("compare", help="compare two searches on the same board")
    add_position_arguments(compare_cmd)
    compare_cmd.add_argument("--change", choices=("algorithm", "depth", "heuristic"), default="algorithm")
    compare_cmd.add_argument("--depth", type=int, choices=DEPTHS, default=3)
    compare_cmd.add_argument("--other-depth", type=int, choices=DEPTHS, default=4)
    compare_cmd.add_argument("--heuristic", choices=HEURISTICS, default="basic")
    replay_cmd = commands.add_parser("replay", help="step through a recorded tournament game")
    replay_cmd.add_argument("--run", choices=RUNS, default="round-robin")
    replay_cmd.add_argument("--game", required=True, help="game_id from the run's games.csv")
    replay_cmd.add_argument("--last", type=int, help="show just the last N recorded drops")
    summary_cmd = commands.add_parser("summary", help="show saved tournament results")
    summary_cmd.add_argument("--run", choices=RUNS, default="round-robin")
    commands.add_parser("positions", help="list available opening and tactical IDs")
    return parser


def main(argv=None):
    parser = parser_for_demo()
    args = parser.parse_args(argv)
    try:
        if args.command == "play":
            position = select_position(args.position, args.moves)
            play(position, AgentSettings(args.agent, args.depth, args.heuristic, args.seed), args.side)
        elif args.command == "compare":
            compare(select_position(args.position, args.moves), args.change,
                    args.depth, args.heuristic, args.other_depth)
        elif args.command == "replay":
            replay(args.run, args.game, args.last)
        elif args.command == "summary":
            show_summary(args.run)
        elif args.command == "positions":
            list_positions()
        else:
            menu()
    except (Back, EOFError, KeyboardInterrupt):
        print("\nLeaving the demo.")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
