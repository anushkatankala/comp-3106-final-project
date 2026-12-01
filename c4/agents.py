import random


def random_move(game, rng=None):
    """Choose a legal column using an optional seeded random generator."""
    moves = game.legal_moves()
    if not moves:
        return None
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
