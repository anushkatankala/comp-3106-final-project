"""Connect Four move search."""

from dataclasses import dataclass
from math import inf

from .engine import Game, MoveResult
from .evaluation import COLUMNS, ROWS, evaluate_basic, evaluate_threat_aware

MOVE_ORDER = (3, 2, 4, 1, 5, 0, 6)  # center first
WIN_SCORE = 10_000
_EVALUATORS = {"basic": evaluate_basic, "threat-aware": evaluate_threat_aware}


@dataclass(frozen=True)
class SearchStats:
    """Counts for one decision, including the starting position."""

    nodes_visited: int
    terminal_leaves: int
    heuristic_leaves: int
    cutoffs: int


@dataclass(frozen=True)
class SearchResult:
    """The move, its score, and the work it took to find it."""

    move: int | None
    score: int
    stats: SearchStats


def search_minimax(
    game: Game, *, depth: int, heuristic: str = "basic"
) -> SearchResult:
    """Search up to depth plies and keep the first best move in MOVE_ORDER.

    A finished game returns no move, with a score for the player indicated by
    the turn count. Searching never applies a move to the input game.
    """
    return _search(game, depth, heuristic, prune=False)


def search_alpha_beta(
    game: Game, *, depth: int, heuristic: str = "basic"
) -> SearchResult:
    """Run minimax with alpha-beta pruning."""
    return _search(game, depth, heuristic, prune=True)


def _search(game: Game, depth: int, heuristic: str, *, prune: bool) -> SearchResult:
    if isinstance(depth, bool) or not isinstance(depth, int):
        raise TypeError("Depth must be an integer")

    # std board has 42 cells, max depth is 42
    if not 1 <= depth <= ROWS * COLUMNS:
        raise ValueError(f"Depth must be between 1 and {ROWS * COLUMNS}")
    if not isinstance(heuristic, str) or heuristic not in _EVALUATORS:
        raise ValueError(f"Unknown heuristic: {heuristic!r}")

    evaluate = _EVALUATORS[heuristic]
    root_player = game.current_player
    nodes_visited = terminal_leaves = heuristic_leaves = cutoffs = 0

    # func to examine one position, recursive
    def visit(
        state: Game, remaining: int, alpha: float, beta: float
    ) -> tuple[int, int | None]:
        nonlocal nodes_visited, terminal_leaves, heuristic_leaves, cutoffs
        nodes_visited += 1

        # check if the game is over before evaluating at the depth limit
        if state.over:
            terminal_leaves += 1
            if state.winner == 0:
                return 0, None
            return (WIN_SCORE if state.winner == root_player else -WIN_SCORE), None

        # no more depth left, base case, evaluate this state
        if remaining == 0:
            heuristic_leaves += 1
            return evaluate(state, root_player), None

        # check if we are at a max node or min node
        maximizing = state.current_player == root_player

        # collect all legal moves at curr state
        legal_moves = state.legal_moves()
        moves = [column for column in MOVE_ORDER if column in legal_moves]

        # now at each legal move, try it with a copy, here is the recursion
        best_score = None
        best_move = None
        for index, column in enumerate(moves):
            child = state.copy()
            if child.play(column, logs=False) != MoveResult.SUCCESS:
                raise RuntimeError(f"Engine rejected legal column {column}")

            # get the score and move after trying this move, recursive call
            score, _ = visit(child, remaining - 1, alpha, beta)

            # update best score and best move
            # keep the old move on a tie; a cutoff can hide a worse reply
            # at max, replace best score if score is bigger than best
            # at min, replace best score if score is smaller than best
            if (
                best_score is None
                or (maximizing and score > best_score)
                or (not maximizing and score < best_score)
            ):
                best_score = score
                best_move = column

            # check if we need to apply ab pruning or not
            if not prune:
                continue

            # if max, get best lower bound max has found
            # if min, get best upper bound min has found
            if maximizing:
                alpha = max(alpha, best_score)
            else:
                beta = min(beta, best_score)

            # node pruning
            if alpha >= beta and index < len(moves) - 1:
                cutoffs += 1
                break

        if best_score is None:
            raise RuntimeError("An unfinished game has no legal moves")

        # return the score and move found for this state
        return best_score, best_move

    # use helper func and start recursion, find best score and best move
    score, move = visit(game, depth, -inf, inf)
    stats = SearchStats(nodes_visited, terminal_leaves, heuristic_leaves, cutoffs)
    return SearchResult(move, score, stats)
