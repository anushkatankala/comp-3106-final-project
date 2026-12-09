"""Legal endgame fixtures and a board scan shared by engine and search tests."""

from c4 import Game, MoveResult


# both games fill the board, only the second one has a winner
# each number is the column to play, in order from first drop to last
DRAW = (
    6, 6, 5, 5, 3, 0, 3, 5, 2, 2, 6, 4, 6, 5, 5, 5, 6, 3, 1, 0, 0,
    3, 2, 4, 1, 6, 2, 3, 3, 2, 4, 2, 4, 4, 4, 1, 0, 1, 1, 0, 1, 0,
)
# the final drop gives player 2 a win on a full board
LAST_MOVE_WIN = (
    4, 2, 2, 1, 0, 0, 5, 4, 5, 3, 1, 5, 2, 1, 1, 4, 5, 4, 2, 3, 6,
    2, 3, 6, 1, 5, 0, 3, 4, 5, 0, 0, 3, 3, 1, 4, 6, 0, 6, 6, 2, 6,
)


# build the board by playing the moves in order
def replay(moves):
    game = Game()
    for column in moves:
        # an illegal drop means the fixture didnt build the board we expected
        if game.play(column, logs=False) != MoveResult.SUCCESS:
            raise AssertionError(f"Illegal move in fixture: {moves}")
    return game


def snapshot(game):
    # save the old cells so changes to the board wont change what we compare to
    board = tuple(tuple(row) for row in game.board)
    # save the turn and result too, a rejected drop should leave those alone
    return board, game.turn, game.current_player, game.over, game.winner


def winning_players(board):
    """Look for four in a row anywhere on the board."""
    # scan the whole board so we can check the engine's last drop result separately
    winners = set()
    for row in range(6):
        for column in range(7):
            disc = board[row][column]
            # empty cells cant start a winning line
            if not disc:
                continue
            # right, up, and both diagonals cover every line from one end
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                # check if the line fits before looking at the next 3 cells
                if 0 <= row + 3 * dr < 6 and 0 <= column + 3 * dc < 7:
                    # all 3 cells need to match the disc we started from
                    if all(board[row + i * dr][column + i * dc] == disc for i in (1, 2, 3)):
                        winners.add(disc)
    return winners
