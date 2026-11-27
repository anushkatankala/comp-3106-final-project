from c4 import Game

if __name__ == "__main__":
    match = Game()
    while(match.over == False):
        match.print_board("_", "X", "O")
        match.play(int(input("Pick a column: ")))
    match.print_board()
    print("Match concluded.")
