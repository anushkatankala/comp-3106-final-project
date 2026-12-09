import random
from enum import Enum

from .engine import Game
from .evaluation import find_winning_columns
from .search import search_alpha_beta, search_minimax


def random_move(game, rng=None):
    """Choose a legal column, or return None when no moves are available."""
    moves = game.legal_moves()
    if not moves:
        return None

    # a seeded rng lets the tournament repeat random choices
    return (rng if rng is not None else random).choice(moves)


def rule_based_move(game: Game) -> int | None:
    """Choose an immediate win, block an immediate threat, or prefer the centre."""
    return rule_based_decision(game)[0]


class RuleReason(Enum):
    WIN = "takes an immediate win"
    BLOCK = "blocks an immediate threat"
    CENTER = "prefers a legal column near the center"


def rule_based_decision(game: Game) -> tuple[int | None, RuleReason | None]:
    """Return the move and the rule that selected it."""
    # a finished game has no moves, even if there are empty spaces left
    moves = game.legal_moves()
    if not moves:
        return None, None

    # keep only legal columns and put the ones closer to the center first
    # this order also decides which move we pick if there are multiple wins or blocks
    moves = [col for col in (3, 2, 4, 1, 5, 0, 6) if col in moves]
    player = game.current_player

    # get the columns that would win for the current player
    our_wins = find_winning_columns(game, player)
    # go thru the ordered moves so we take the first win before checking for blocks
    for col in moves:
        if col in our_wins:
            return col, RuleReason.WIN

    # 3 - player gives us the other player, so we can check their threats directly
    their_wins = find_winning_columns(game, 3 - player)
    # dropping in their winning column takes away that spot
    for col in moves:
        if col in their_wins:
            return col, RuleReason.BLOCK

    # no immediate win or block, just take the first legal column in our order
    return moves[0], RuleReason.CENTER


def minimax_move(game: Game, *, depth: int, heuristic: str = "basic") -> int | None:
    """Pick a move with minimax."""
    return search_minimax(game, depth=depth, heuristic=heuristic).move


def alpha_beta_move(game: Game, *, depth: int, heuristic: str = "basic") -> int | None:
    """Pick a move with alpha-beta."""
    return search_alpha_beta(game, depth=depth, heuristic=heuristic).move
