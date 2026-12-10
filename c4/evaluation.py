"""Score unfinished Connect Four boards from a player's perspective."""

from .engine import Game

# store constants for game
ROWS = 6
COLUMNS = 7
CENTER_COLUMN = 3 # cols from left to right are 0 1 2 3 4 5 6
CENTER_POINTS = 3 # each center disc is worth 3 points in the heuristic

# a window is 4 cells in a row that could make a winning line
# more of a player's discs in an open window = more points
WINDOW_POINTS = (0, 1, 6, 24)

# for threat aware heuristic
WINNING_COLUMN_POINTS = 80
IMMEDIATE_TURN_POINTS = 120

# directions used to find lines of 4; reverse directions would repeat them
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))

# helper function
def _four_cell_windows():
    """Yield each possible line of four exactly once."""
    for row_step, column_step in DIRECTIONS:
        for row in range(ROWS):
            for column in range(COLUMNS):
                end_row = row + 3 * row_step
                end_column = column + 3 * column_step
                # make sure all four cells fit on the board
                if 0 <= end_row < ROWS and 0 <= end_column < COLUMNS:
                    yield tuple(
                        (row + offset * row_step, column + offset * column_step)
                        for offset in range(4)
                    )

# uses helper func to store all possible windows in a game as coords
# the coordinates stay the same from game to game
WINDOWS = tuple(_four_cell_windows())

# the evaluator using the basic heuristic
def evaluate_basic(game: Game, root_player: int) -> int:
    """Score center discs and unblocked lines on an unfinished board."""
    # checks if game is over or invalid player
    if game.over:
        raise ValueError("Heuristics evaluate unfinished games")
    if root_player not in (1, 2):
        raise ValueError("The root player must be 1 or 2")

    # get game board and opponent
    board = game.board
    opponent = 3 - root_player

    # start with the center column, get # of discs for each player, then find our score
    # this can tell us who is looking better for the center
    # implements center control feature of the basic heuristic
    center = [row[CENTER_COLUMN] for row in board]
    score = CENTER_POINTS * (center.count(root_player) - center.count(opponent))

    # go thru every possible window
    for window in WINDOWS:
        # for this window, get the discs played in this and which player owns them
        cells = [board[row][column] for row, column in window]

        # collect num of cells each player has in this window
        ours = cells.count(root_player)
        theirs = cells.count(opponent)

        # both players in the same window means neither can finish it
        # it doesnt contribute to the heuristic
        if ours and theirs:
            continue

        # calculate score
        score += WINDOW_POINTS[ours] - WINDOW_POINTS[theirs]

    return score

# evaluator for the threat aware heuristic
def evaluate_threat_aware(game: Game, root_player: int) -> int:
    """Give extra weight to wins a player can reach in one drop."""

    # uses basic eval first and gets score
    score = evaluate_basic(game, root_player)

    # gets opponent
    opponent = 3 - root_player

    # find which columns would win for each player with one drop
    our_wins = find_winning_columns(game, root_player)
    their_wins = find_winning_columns(game, opponent)

    # edits score using the winning columns per player
    score += WINNING_COLUMN_POINTS * (len(our_wins) - len(their_wins))

    # if root player moves next and can win, increase score
    # if opponent moves next and can win, decrease score
    if game.current_player == root_player and our_wins:
        score += IMMEDIATE_TURN_POINTS
    elif game.current_player == opponent and their_wins:
        score -= IMMEDIATE_TURN_POINTS

    return score

# helper function
def find_winning_columns(game: Game, player: int) -> set[int]:
    """Find columns where the player could win with one drop."""
    winning_columns = set()

    # find where a disc would land in each available column
    landing_cells = set()
    for column in range(COLUMNS):
        row = game.find_next(column)
        if row >= 0:
            landing_cells.add((row, column))

    # similar to in basic, go thru each window for all possible windows
    for window in WINDOWS:

        # for this window, get the discs played in this and which player owns them
        cells = [game.board[row][column] for row, column in window]

        # check for 3 discs and an empty cell; the gap must also be playable
        if cells.count(player) == 3 and cells.count(0) == 1:
            gap = window[cells.index(0)]
            # check if gap is playable, a winning gap only counts if a disc can land there now
            if gap in landing_cells:
                winning_columns.add(gap[1])

    return winning_columns
