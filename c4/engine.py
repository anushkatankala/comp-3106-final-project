from copy import deepcopy
from enum import IntEnum

class MoveResult(IntEnum):
    SUCCESS = 0
    COLUMN_FULL = -1
    INVALID_COLUMN = -2
    GAME_OVER = -3


class Game:
    def __init__(self, p1 = "MAX", p2 = "MIN"):
        self.over = False
        self.winner = 0
        self.turn = 0
        self.p1 = p1
        self.p2 = p2
        self.board = [[0 for _ in range(7)] for _ in range(6)] # 👶🫴🫱 67!!!

    def in_range(self, row, col):
        return 0 <= row <= 5 and 0 <= col <= 6

    def find_next(self, col):
        # bool counts as int in python, so check it separately
        # check the type before comparing the column number or indexing the board
        if isinstance(col, bool) or not isinstance(col, int) or not 0 <= col <= 6:
            return MoveResult.INVALID_COLUMN

        # start at the bottom and take the first empty row
        for row in range(6):
            if self.board[row][col] == 0:
                return row
        # we checked all 6 rows and none were empty
        return MoveResult.COLUMN_FULL



    def copy(self):
        return deepcopy(self)

    def legal_moves(self):
        if self.over:
            return []

        moves = []
        for col in range(7):
            if self.find_next(col) != MoveResult.COLUMN_FULL:
                moves.append(col)
        return moves

    @property
    def current_player(self) -> int:
        """Player 1 on even turns, player 2 on odd turns."""
        return self.turn % 2 + 1

    def check_win(self, r, c):
        player = self.current_player
        axes = [ [(0, 1), (0, -1)], [(1, 0), (-1, 0)], [(1, 1), (-1, -1)], [(1, -1), (-1, 1)] ]

        for axis in axes:
            length = 1
            for dr, dc in axis:
                for k in [1, 2, 3]:
                    next_row = r + k * dr
                    next_col = c + k * dc
                    if self.in_range(next_row, next_col) and self.board[next_row][next_col] == player:
                        length += 1
                    else:
                        break
            if length >= 4:
                self.over = True
                self.winner = player
                return True

        return False

    def print_board(self, blank = " ", char1 = "X", char2 = "O"):
        for row in range(5, -1, -1):
            for col in range(7):
                if self.board[row][col] == 1:
                    print(char1, end="")
                elif self.board[row][col] == 2:
                    print(char2, end="")
                else:
                    print(blank, end="")
            print()
        return
    
    def whose_turn(self):
        return self.p1 if self.current_player == 1 else self.p2

    def play(self, col, logs=True):
        if(self.over):
            if logs:
                print("Game is already over.")
            return MoveResult.GAME_OVER

        next_open_space = self.find_next(col)
        if (next_open_space < 0):
            if logs:
                print("Invalid play.")
            return next_open_space
        # else:
        self.board[next_open_space][col] = self.current_player

        if self.check_win(next_open_space, col):
            if logs:
                print(self.whose_turn() + " has won.")
        elif (self.turn == 41):
            if logs:
                print("Draw.")
            self.over = True
        
        self.turn += 1

        return MoveResult.SUCCESS
        


    

