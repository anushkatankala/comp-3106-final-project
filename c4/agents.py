import random


def random_move(game):
    """Choose a legal column, or return None when no moves are available."""
    moves = game.legal_moves()
    if not moves:
        return None
    return random.choice(moves)
