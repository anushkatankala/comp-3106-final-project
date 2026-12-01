"""Depth-limited adversarial search over the Connect Four engine."""

from dataclasses import dataclass
from math import inf

from .engine import Game, MoveResult
from .evaluation import COLUMNS, ROWS, evaluate_basic, evaluate_threat_aware

MOVE_ORDER = (3, 2, 4, 1, 5, 0, 6)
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
    """The chosen column and backed-up score for the starting player."""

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
    """Return the minimax decision while pruning branches that cannot improve it."""
    return _search(game, depth, heuristic, prune=True)


def _search(game: Game, depth: int, heuristic: str, *, prune: bool) -> SearchResult:
    if isinstance(depth, bool) or not isinstance(depth, int):
        raise TypeError("Depth must be an integer")
    if not 1 <= depth <= ROWS * COLUMNS:
        raise ValueError(f"Depth must be between 1 and {ROWS * COLUMNS}")
    if not isinstance(heuristic, str) or heuristic not in _EVALUATORS:
        raise ValueError(f"Unknown heuristic: {heuristic!r}")

    evaluate = _EVALUATORS[heuristic]
    root_player = game.current_player
    nodes_visited = terminal_leaves = heuristic_leaves = cutoffs = 0

    def visit(
        state: Game, remaining: int, alpha: float, beta: float
    ) -> tuple[int, int | None]:
        nonlocal nodes_visited, terminal_leaves, heuristic_leaves, cutoffs
        nodes_visited += 1
        if state.over:
            terminal_leaves += 1
            if state.winner == 0:
                return 0, None
            return (WIN_SCORE if state.winner == root_player else -WIN_SCORE), None
        if remaining == 0:
            heuristic_leaves += 1
            return evaluate(state, root_player), None

        maximizing = state.current_player == root_player
        legal_moves = set(state.legal_moves())
        moves = [column for column in MOVE_ORDER if column in legal_moves]
        best_score = None
        best_move = None
        for index, column in enumerate(moves):
            child = state.copy()
            if child.play(column, logs=False) != MoveResult.SUCCESS:
                raise RuntimeError(f"Engine rejected legal column {column}")
            score, _ = visit(child, remaining - 1, alpha, beta)
            # An equal returned bound does not prove this move ties the incumbent.
            if best_score is None or (score > best_score if maximizing else score < best_score):
                best_score = score
                best_move = column
            if prune:
                if maximizing:
                    alpha = max(alpha, best_score)
                else:
                    beta = min(beta, best_score)
                if alpha >= beta and index + 1 < len(moves):
                    cutoffs += 1
                    break

        if best_score is None:
            raise RuntimeError("An unfinished game has no legal moves")
        return best_score, best_move

    score, move = visit(game, depth, -inf, inf)
    stats = SearchStats(nodes_visited, terminal_leaves, heuristic_leaves, cutoffs)
    return SearchResult(move, score, stats)
