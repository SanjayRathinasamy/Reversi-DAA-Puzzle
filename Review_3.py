import tkinter as tk
from tkinter import messagebox

BOARD = 8
CELL = 80

PLAYER = "X"
AI = "O"
EMPTY = " "

BG_MAIN = "#1b1b1b"
BG_BOARD = "#1e7f5c"
FG_TEXT = "#f5f5dc"
BG_PANEL = "#252525"

DIRS = [(0,1),(1,1),(1,0),(1,-1),
        (0,-1),(-1,-1),(-1,0),(-1,1)]

WEIGHTS = [
[100,-20,10,5,5,10,-20,100],
[-20,-50,-2,-2,-2,-2,-50,-20],
[10,-2,-1,-1,-1,-1,-2,10],
[5,-2,-1,-1,-1,-1,-2,5],
[5,-2,-1,-1,-1,-1,-2,5],
[10,-2,-1,-1,-1,-1,-2,10],
[-20,-50,-2,-2,-2,-2,-50,-20],
[100,-20,10,5,5,10,-20,100]
]

# --------------------------------------------------
# DIFFICULTY CONFIG
# Easy   → merge sort index 2 (3rd best), depth 1
# Medium → merge sort index 1 (2nd best), depth 2
# Hard   → merge sort index 0 (best),     depth 3
# --------------------------------------------------
DIFFICULTY_CONFIG = {
    "Easy":   {"move_index": 2, "depth": 1},
    "Medium": {"move_index": 1, "depth": 2},
    "Hard":   {"move_index": 0, "depth": 3},
}

# ---------- GRAPH ----------
class GridGraph:
    def __init__(self):
        self.adj = {i: [] for i in range(64)}
        for r in range(8):
            for c in range(8):
                u = r*8+c
                for dx,dy in DIRS:
                    nr,nc = r+dx,c+dy
                    if 0<=nr<8 and 0<=nc<8:
                        self.adj[u].append(nr*8+nc)

# ---------- GAME ----------
class ReversiDAA:

    def __init__(self):

        self.graph = GridGraph()
        self.difficulty = "Medium"  # default

        self.root = tk.Tk()
        self.root.title("Reversi — DAA Project")
        self.root.state("zoomed")
        self.root.configure(bg=BG_MAIN)

        self.board=[[EMPTY]*8 for _ in range(8)]

        self.player_turn=True
        self.game_over=False
        self.match_time=0

        # DP cache
        self.dp_cache={}

        self.init_board()
        self.build_ui()
        self.draw_board()
        self.update_timer()
        self.update_labels()

        self.root.mainloop()

# ---------- UI ----------
    def build_ui(self):

        container=tk.Frame(self.root,bg=BG_MAIN)
        container.pack(expand=True)

        self.canvas=tk.Canvas(
            container,
            width=BOARD*CELL,
            height=BOARD*CELL,
            bg=BG_BOARD,
            highlightthickness=4
        )

        self.canvas.grid(row=0,column=0,padx=40,pady=40)
        self.canvas.bind("<Button-1>",self.player_click)

        panel=tk.Frame(container,bg=BG_PANEL,padx=16,pady=16)
        panel.grid(row=0,column=1,sticky="n",padx=(0,20),pady=40)

        tk.Label(panel,text="REVERSI",fg="#4ecca3",bg=BG_PANEL,
                 font=("Consolas",22,"bold")).pack(pady=(0,12))

        self.status=tk.Label(panel,fg=FG_TEXT,bg=BG_PANEL,font=("Segoe UI",16))
        self.status.pack(pady=8)

        self.score=tk.Label(panel,fg=FG_TEXT,bg=BG_PANEL,font=("Segoe UI",15))
        self.score.pack(pady=8)

        self.timer_label=tk.Label(panel,fg="#aaaaaa",bg=BG_PANEL,font=("Consolas",14))
        self.timer_label.pack(pady=8)

        # ---- Difficulty Selector ----
        tk.Frame(panel,bg="#3a3a3a",height=1).pack(fill="x",pady=10)

        tk.Label(panel,text="Difficulty",fg="#aaaaaa",bg=BG_PANEL,
                 font=("Segoe UI",12)).pack()

        btn_row=tk.Frame(panel,bg=BG_PANEL)
        btn_row.pack(pady=6)

        self.diff_buttons={}
        colors={"Easy":"#27ae60","Medium":"#e67e22","Hard":"#c0392b"}

        for level in ("Easy","Medium","Hard"):
            b=tk.Button(
                btn_row,text=level,width=7,
                font=("Segoe UI",11,"bold"),
                bg=colors[level] if level==self.difficulty else "#3a3a3a",
                fg="white",
                activebackground=colors[level],activeforeground="white",
                relief="flat",cursor="hand2",
                command=lambda l=level: self.set_difficulty(l)
            )
            b.pack(side="left",padx=3)
            self.diff_buttons[level]=(b,colors[level])

        self.diff_info=tk.Label(
            panel,
            text=self._diff_description(self.difficulty),
            fg="#888888",bg=BG_PANEL,
            font=("Segoe UI",10),
            wraplength=220,justify="center"
        )
        self.diff_info.pack(pady=(2,6))

        tk.Frame(panel,bg="#3a3a3a",height=1).pack(fill="x",pady=10)
        # ---------------------------------

        tk.Button(panel,text="Game Description",width=24,
                  font=("Segoe UI",13),
                  bg="#2e2e2e",fg=FG_TEXT,
                  activebackground="#4ecca3",activeforeground="#1b1b1b",
                  relief="flat",cursor="hand2",
                  command=self.show_description).pack(pady=6)

        tk.Button(panel,text="Restart",width=24,
                  font=("Segoe UI",13),
                  bg="#2e2e2e",fg=FG_TEXT,
                  activebackground="#4ecca3",activeforeground="#1b1b1b",
                  relief="flat",cursor="hand2",
                  command=self.restart).pack(pady=6)

        tk.Button(panel,text="Exit",width=24,
                  font=("Segoe UI",13),
                  bg="#2e2e2e",fg=FG_TEXT,
                  activebackground="#4ecca3",activeforeground="#1b1b1b",
                  relief="flat",cursor="hand2",
                  command=self.root.destroy).pack(pady=6)

    def _diff_description(self,level):
        return {
            "Easy":   "3rd-best move  |  Depth 1",
            "Medium": "2nd-best move  |  Depth 2",
            "Hard":   "Best move       |  Depth 3",
        }[level]

    def set_difficulty(self,level):
        self.difficulty=level
        for lbl,(btn,active_color) in self.diff_buttons.items():
            btn.configure(bg=active_color if lbl==level else "#3a3a3a")
        self.diff_info.configure(text=self._diff_description(level))
        self.dp_cache.clear()  # clear cache when depth changes

# ---------- DESCRIPTION ----------
    def show_description(self):
        messagebox.showinfo(
            "Game Rules",
            "Reversi:\nPlace a disc to capture opponent discs.\n"
            "If a player has no move, turn is skipped.\n"
            "If both cannot move, game ends.\n\n"
            "Difficulty:\n"
            "  Easy   — 3rd best move, depth 1\n"
            "  Medium — 2nd best move, depth 2\n"
            "  Hard   — Best move,      depth 3"
        )

# ---------- BOARD ----------
    def init_board(self):
        self.board[3][3]=PLAYER
        self.board[4][4]=PLAYER
        self.board[3][4]=AI
        self.board[4][3]=AI

    def draw_board(self):
        self.canvas.delete("all")
        valid_cells=self.moves(self.board,PLAYER) if self.player_turn else []

        for r in range(8):
            for c in range(8):
                self.canvas.create_rectangle(
                    c*CELL,r*CELL,
                    (c+1)*CELL,(r+1)*CELL,
                    outline="#0b3d2e"
                )
                # highlight valid moves for player
                if self.player_turn and (r,c) in valid_cells:
                    self.canvas.create_rectangle(
                        c*CELL+2,r*CELL+2,
                        (c+1)*CELL-2,(r+1)*CELL-2,
                        outline="#4ecca3",width=2,fill=""
                    )
                if self.board[r][c]!=EMPTY:
                    color="black" if self.board[r][c]==PLAYER else "white"
                    self.canvas.create_oval(
                        c*CELL+10,r*CELL+10,
                        (c+1)*CELL-10,(r+1)*CELL-10,
                        fill=color
                    )

# ---------- MOVE LOGIC ----------
    def valid(self,b,t,r,c):
        if not(0<=r<8 and 0<=c<8) or b[r][c]!=EMPTY:
            return []

        opp=PLAYER if t==AI else AI
        flips=[]
        for dx,dy in DIRS:
            path=[]
            nr,nc=r+dx,c+dy
            while 0<=nr<8 and 0<=nc<8:
                if b[nr][nc]==opp:
                    path.append((nr,nc))
                elif b[nr][nc]==t:
                    flips.extend(path)
                    break
                else:
                    break
                nr+=dx
                nc+=dy
        return flips

    def moves(self,b,t):
        return [(r,c) for r in range(8)
                for c in range(8)
                if self.valid(b,t,r,c)]

# ---------- BACKTRACKING ----------
    def apply_move(self,board,turn,r,c):
        flips=self.valid(board,turn,r,c)
        board[r][c]=turn
        for x,y in flips:
            board[x][y]=turn
        return flips

    def undo_move(self,board,turn,r,c,flips):
        board[r][c]=EMPTY
        opp=PLAYER if turn==AI else AI
        for x,y in flips:
            board[x][y]=opp

# ---------- DIVIDE & CONQUER ----------
    def evaluate_dc(self,b,r1,c1,r2,c2):
        if r1>r2 or c1>c2:
            return 0
        if r1==r2 and c1==c2:
            if b[r1][c1]==AI:
                return WEIGHTS[r1][c1]
            elif b[r1][c1]==PLAYER:
                return -WEIGHTS[r1][c1]
            return 0
        rm=(r1+r2)//2
        cm=(c1+c2)//2
        return (
            self.evaluate_dc(b,r1,c1,rm,cm)+
            self.evaluate_dc(b,r1,cm+1,rm,c2)+
            self.evaluate_dc(b,rm+1,c1,r2,cm)+
            self.evaluate_dc(b,rm+1,cm+1,r2,c2)
        )

# ---------- MINIMAX + ALPHA-BETA + DP ----------
    def board_key(self,b):
        return ''.join(''.join(row) for row in b)

    def minimax(self,depth,maximizing,alpha=-99999,beta=99999):
        key=(self.board_key(self.board),depth,maximizing)
        if key in self.dp_cache:
            return self.dp_cache[key]

        if depth==0:
            score=self.evaluate_dc(self.board,0,0,7,7)
            self.dp_cache[key]=score
            return score

        turn=AI if maximizing else PLAYER
        moves_list=self.moves(self.board,turn)

        if not moves_list:
            score=self.evaluate_dc(self.board,0,0,7,7)
            self.dp_cache[key]=score
            return score

        best=-99999 if maximizing else 99999

        for r,c in moves_list:
            flips=self.apply_move(self.board,turn,r,c)
            val=self.minimax(depth-1,not maximizing,alpha,beta)
            self.undo_move(self.board,turn,r,c,flips)

            if maximizing:
                best=max(best,val)
                alpha=max(alpha,val)
                if beta<=alpha:
                    break
            else:
                best=min(best,val)
                beta=min(beta,val)
                if beta<=alpha:
                    break

        self.dp_cache[key]=best
        return best

# ---------- MERGE SORT ----------
    def merge_sort(self,arr):
        if len(arr)<=1:
            return arr
        mid=len(arr)//2
        left=self.merge_sort(arr[:mid])
        right=self.merge_sort(arr[mid:])
        return self.merge(left,right)

    def merge(self,left,right):
        res=[]
        i=j=0
        while i<len(left) and j<len(right):
            if left[i][1]>right[j][1]:
                res.append(left[i])
                i+=1
            else:
                res.append(right[j])
                j+=1
        return res+left[i:]+right[j:]

# ---------- AI MOVE ----------
    def ai_turn(self):
        if self.game_over:
            return

        ai_moves=self.moves(self.board,AI)
        if not ai_moves:
            messagebox.showinfo("Skip","Computer has no moves. Player continues.")
            self.player_turn=True
            self.after_move_checks()
            return

        # Read difficulty config
        config     = DIFFICULTY_CONFIG[self.difficulty]
        depth      = config["depth"]
        move_index = config["move_index"]

        scored=[]
        for r,c in ai_moves:
            flips=self.apply_move(self.board,AI,r,c)
            score=self.minimax(depth,False)   # depth varies by difficulty
            self.undo_move(self.board,AI,r,c,flips)
            scored.append(((r,c),score))

        # Merge sort: ranks all moves best → worst
        sorted_moves=self.merge_sort(scored)

        # Safety clamp: if fewer moves than index, pick last available
        chosen_index=min(move_index,len(sorted_moves)-1)

        # Easy=index 2 (3rd best), Medium=index 1 (2nd), Hard=index 0 (best)
        best=sorted_moves[chosen_index][0]

        self.apply_move(self.board,AI,best[0],best[1])

        self.draw_board()
        self.update_labels()
        self.player_turn=True
        self.after_move_checks()

# ---------- PLAYER MOVE ----------
    def player_click(self,e):
        if not self.player_turn or self.game_over:
            return
        r,c=e.y//CELL,e.x//CELL
        if not self.valid(self.board,PLAYER,r,c):
            return
        self.apply_move(self.board,PLAYER,r,c)
        self.player_turn=False
        self.draw_board()
        self.update_labels()
        self.after_move_checks()

# ---------- TURN MANAGEMENT ----------
    def after_move_checks(self):
        player_moves=self.moves(self.board,PLAYER)
        ai_moves=self.moves(self.board,AI)
        if not player_moves and not ai_moves:
            self.end_game()
            return
        if not player_moves and ai_moves:
            messagebox.showinfo("Skip","Player has no moves. Computer plays.")
            self.player_turn=False
            self.root.after(500,self.ai_turn)
            return
        if not ai_moves and player_moves:
            messagebox.showinfo("Skip","Computer has no moves. Player continues.")
            self.player_turn=True
            return
        if not self.player_turn:
            self.root.after(500,self.ai_turn)

# ---------- GAME OVER ----------
    def end_game(self):
        self.game_over=True
        p=sum(r.count(PLAYER) for r in self.board)
        a=sum(r.count(AI) for r in self.board)
        result="You Win! 🎉" if p>a else "Computer Wins! 🤖" if a>p else "Draw!"
        messagebox.showinfo("Game Over",f"{result}\nPlayer: {p}  |  Computer: {a}")

# ---------- TIMER ----------
    def update_timer(self):
        if not self.game_over:
            self.match_time+=1
            self.timer_label.config(text=f"⏱  {self.match_time}s")
            self.root.after(1000,self.update_timer)

# ---------- LABELS ----------
    def update_labels(self):
        p=sum(r.count(PLAYER) for r in self.board)
        a=sum(r.count(AI) for r in self.board)
        self.status.config(text="Your Turn ⬛" if self.player_turn else "Computer ⬜")
        self.score.config(text=f"Player: {p}   Computer: {a}")

# ---------- RESTART ----------
    def restart(self):
        self.board=[[EMPTY]*8 for _ in range(8)]
        self.init_board()
        self.player_turn=True
        self.game_over=False
        self.match_time=0
        self.dp_cache.clear()
        self.draw_board()
        self.update_labels()
        self.update_timer()

# ---------- RUN GAME ----------
ReversiDAA()