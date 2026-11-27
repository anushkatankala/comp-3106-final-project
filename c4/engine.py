class Game:
    def __init__(self, p1 = "MAX", p2 = "MIN"):
        self.over = False
        self.winner = 0
        self.turn = 0
        self.p1 = p1
        self.p2 = p2
        self.board = [[0 for _ in range(7)] for _ in range(6)] # 👶🫴🫱 67!!!

    def in_range(self, row, col):
        return (0 <= row and row < 6 and 0 <= col and col < 7)

    def find_next(self, col):
        if (0 <= col and col < 7):
            for i in range(6):
                if (self.board[i][col] == 0):
                    return i
            return -1
        return -2

    """
    def check_win(self, r, c):
        for i in [-1, 0, 1]:
            for j in [-1, 0, 1]:
                if ((i, j) != (0, 0) and (i, j) != (1, 0)):
                    length = 1
                    for k in [1, 2, 3]:
                        if(self.in_range(r + k * i, c + k * j) and self.board[r + k * i][c + k * j] == self.turn % 2 + 1):
                            length += 1

                        else:
                            break
                    if length == 4:
                        self.over = True
                        return True
        self.over = False
        return False
    """

    def check_win(self, r, c):
        axes = [ [(0, 1), (0, -1)], [(1, 0), (-1, 0)], [(1, 1), (-1, -1)], [(1, -1), (-1, 1)] ]

        for axis in axes:
            length = 1
            for dr, dc in axis:
                for k in [1, 2, 3]:
                    if self.in_range(r + k * dr, c + k * dc) and self.board[r + k * dr][c + k * dc] == self.turn % 2 + 1:
                        length += 1
                    else:
                        break
            if length >= 4:
                self.over = True
                self.winner = self.turn % 2 + 1
                return True

        self.over = False
        return False

    def print_board(self, blank = " ", char1 = "X", char2 = "O"):
        for i in range(5, -1, -1):
            for j in range(7):
                print(char1 if self.board[i][j] == 1 else char2 if self.board[i][j] == 2 else blank, end="")
            print()
        return
    
    def whose_turn(self):
        return self.p1 if (self.turn % 2 == 0) else self.p2

    def play(self, col):
        if(self.over):
            print("Game is already over.")
            return -3

        next_open_space = self.find_next(col)
        if (next_open_space < 0):
            print("Invalid play.")
            return next_open_space
        # else:
        self.board[next_open_space][col] = self.turn % 2 + 1

        if self.check_win(next_open_space, col):
            print(self.whose_turn() + " has won.")
        elif (self.turn == 41):
            print("Draw.")
            self.over = True
        
        self.turn += 1

        return 0
        


    

