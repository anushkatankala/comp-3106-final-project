import random

from .engine import Game
from .search import search_alpha_beta, search_minimax


def random_move(game, rng=None):
    """Choose a legal column, or return None when no moves are available."""
    moves = game.legal_moves()
    if not moves:
        return None

    # a seeded rng lets the tournament repeat random choices
    return (rng if rng is not None else random).choice(moves)


def rule_based_move(game):
    """Choose an immediate win, block an immediate threat, or prefer the centre."""
    moves = game.legal_moves()
    if not moves:
        return None

    #sort moves center priotized
    centre_first = [3, 2, 4, 1, 5, 0, 6]
    moves = [col for col in centre_first if col in moves]

    # check if a play is a winning move
    for col in moves:
        simulation = game.copy()
        simulation.play(col, logs=False)
        if simulation.winner != 0:
            return col

    # block opponents winning line
    for col in moves:
        simulation = game.copy()
        simulation.turn += 1
        simulation.play(col, logs=False)
        if simulation.winner != 0:
            return col

    # play closest to the center
    return moves[0]


def minimax_move(game: Game, *, depth: int, heuristic: str = "basic") -> int | None:
    """Pick a move with minimax."""
    return search_minimax(game, depth=depth, heuristic=heuristic).move


def alpha_beta_move(game: Game, *, depth: int, heuristic: str = "basic") -> int | None:
    """Pick a move with alpha-beta."""
    return search_alpha_beta(game, depth=depth, heuristic=heuristic).move
