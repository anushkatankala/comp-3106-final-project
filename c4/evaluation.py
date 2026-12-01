"""Score unfinished Connect Four boards from a player's perspective."""

from .engine import Game

ROWS = 6
COLUMNS = 7
CENTER_COLUMN = 3
CENTER_POINTS = 3
WINDOW_POINTS = (0, 1, 6, 24)
WINNING_COLUMN_POINTS = 80
IMMEDIATE_TURN_POINTS = 120
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _four_cell_windows():
    """Yield each possible line of four exactly once."""
    for row_step, column_step in DIRECTIONS:
        for row in range(ROWS):
            for column in range(COLUMNS):
                end_row = row + 3 * row_step
                end_column = column + 3 * column_step
                if 0 <= end_row < ROWS and 0 <= end_column < COLUMNS:
                    yield tuple(
                        (row + offset * row_step, column + offset * column_step)
                        for offset in range(4)
                    )


WINDOWS = tuple(_four_cell_windows())


def evaluate_basic(game: Game, root_player: int) -> int:
    """Score center discs and unblocked lines on an unfinished board."""
    return _score_board(game, root_player)


def evaluate_threat_aware(game: Game, root_player: int) -> int:
    """Add points for distinct winning drops and for being able to act now."""
    winning_columns: tuple[set[int], set[int]] = (set(), set())
    score = _score_board(game, root_player, winning_columns)
    root_index = root_player - 1
    score += WINNING_COLUMN_POINTS * (
        len(winning_columns[root_index]) - len(winning_columns[1 - root_index])
    )

    next_player = game.current_player
    if winning_columns[next_player - 1]:
        score += IMMEDIATE_TURN_POINTS if next_player == root_player else -IMMEDIATE_TURN_POINTS
    return score


def _score_board(
    game: Game,
    root_player: int,
    winning_columns: tuple[set[int], set[int]] | None = None,
) -> int:
    if game.over:
        raise ValueError("Heuristics evaluate unfinished games")
    if root_player not in (1, 2):
        raise ValueError("The root player must be 1 or 2")

    board = game.board
    landing_cells = set()
    if winning_columns is not None:
        for column in range(COLUMNS):
            row = game.find_next(column)
            if row >= 0:
                landing_cells.add((row, column))

    center = [row[CENTER_COLUMN] for row in board]
    score = CENTER_POINTS * (center.count(1) - center.count(2))

    for window in WINDOWS:
        cells = [board[row][column] for row, column in window]
        ones = cells.count(1)
        twos = cells.count(2)
        if ones and twos:
            continue
        score += WINDOW_POINTS[ones] - WINDOW_POINTS[twos]
        if winning_columns is not None and (ones == 3 or twos == 3):
            gap = window[cells.index(0)]
            if gap in landing_cells:
                winning_columns[0 if ones == 3 else 1].add(gap[1])

    return score if root_player == 1 else -score
