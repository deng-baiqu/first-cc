import tkinter as tk
from tkinter import messagebox, ttk
import random
from collections.abc import Callable

# ── Constants ──────────────────────────────────────────────

LEVELS = {
    "初级":  (9, 9, 10),
    "中级":  (16, 16, 40),
    "高级":  (16, 30, 99),
}

CELL_SIZE = 28
NUM_COLORS = {
    1: "#0000ff", 2: "#008000", 3: "#ff0000",
    4: "#000080", 5: "#800000", 6: "#008080",
    7: "#000000", 8: "#808080",
}

# ── Game Logic ─────────────────────────────────────────────

class MinesweeperGame:
    def __init__(self, rows: int, cols: int, mine_count: int):
        self.rows = rows
        self.cols = cols
        self.mine_count = mine_count
        self.board: list[list[dict]] = []
        self.started = False
        self.game_over = False
        self.won = False
        self.flags_placed = 0
        self.revealed_count = 0
        self._init_board()

    def _init_board(self):
        self.board = []
        for r in range(self.rows):
            row = []
            for c in range(self.cols):
                row.append({
                    "mine": False,
                    "revealed": False,
                    "flagged": False,
                    "adjacent": 0,
                })
            self.board.append(row)

    def place_mines(self, safe_r: int, safe_c: int):
        """Place mines avoiding the safe zone around (safe_r, safe_c)."""
        # Build safe zone (3x3 around first click)
        safe_zone = set()
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = safe_r + dr, safe_c + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    safe_zone.add((nr, nc))

        # Gather candidate positions
        candidates = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if (r, c) not in safe_zone
        ]

        # Place mines
        placed = random.sample(candidates, min(self.mine_count, len(candidates)))
        for r, c in placed:
            self.board[r][c]["mine"] = True

        # Compute adjacent counts
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c]["mine"]:
                    continue
                count = 0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < self.rows and 0 <= nc < self.cols and self.board[nr][nc]["mine"]:
                            count += 1
                self.board[r][c]["adjacent"] = count

    def reveal(self, r: int, c: int) -> list[tuple[int, int]]:
        """Reveal cell. Returns list of cells that changed (r, c, is_mine)."""
        changed = []
        if self.board[r][c]["revealed"] or self.board[r][c]["flagged"]:
            return changed

        self.board[r][c]["revealed"] = True
        self.revealed_count += 1

        if self.board[r][c]["mine"]:
            self.game_over = True
            changed.append((r, c))
            return changed

        changed.append((r, c))

        if self.board[r][c]["adjacent"] == 0:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        changed.extend(self.reveal(nr, nc))

        return changed

    def toggle_flag(self, r: int, c: int):
        cell = self.board[r][c]
        if cell["revealed"]:
            return
        if cell["flagged"]:
            cell["flagged"] = False
            self.flags_placed -= 1
        else:
            cell["flagged"] = True
            self.flags_placed += 1

    def chord(self, r: int, c: int) -> list[tuple[int, int]]:
        """If a revealed number cell has matching flags around it, reveal the rest."""
        cell = self.board[r][c]
        if not cell["revealed"] or cell["adjacent"] == 0:
            return []

        # Count flags in neighbors
        flag_count = 0
        neighbors = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    if self.board[nr][nc]["flagged"]:
                        flag_count += 1
                    elif not self.board[nr][nc]["revealed"]:
                        neighbors.append((nr, nc))

        if flag_count != cell["adjacent"]:
            return []

        changed = []
        for nr, nc in neighbors:
            if not self.board[nr][nc]["flagged"] and not self.board[nr][nc]["revealed"]:
                changed.extend(self.reveal(nr, nc))
                if self.game_over:
                    break
        return changed

    def check_win(self) -> bool:
        if self.revealed_count + self.mine_count == self.rows * self.cols:
            self.game_over = True
            self.won = True
            # Auto-flag remaining mines
            for r in range(self.rows):
                for c in range(self.cols):
                    if self.board[r][c]["mine"] and not self.board[r][c]["flagged"]:
                        self.board[r][c]["flagged"] = True
                        self.flags_placed += 1
            return True
        return False

    def reveal_all_mines(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.board[r][c]["mine"] and not self.board[r][c]["flagged"]:
                    self.board[r][c]["revealed"] = True


# ── 3D Border Button Cell ─────────────────────────────────

class CellButton(tk.Canvas):
    """A single cell drawn as a canvas with raised/sunken 3D borders."""

    COLORS_UP = {
        "top": "#ffffff", "left": "#ffffff",
        "bottom": "#7b7b7b", "right": "#7b7b7b",
        "bg": "#c0c0c0",
    }
    COLORS_DOWN = {
        "top": "#7b7b7b", "left": "#7b7b7b",
        "bottom": "#ffffff", "right": "#ffffff",
        "bg": "#bdbdbd",
    }

    def __init__(self, parent, size=CELL_SIZE, **kwargs):
        self._size = size
        super().__init__(parent, width=size, height=size,
                         highlightthickness=0, bd=0, **kwargs)
        self._state = "up"
        self._content = None
        self._content_id = None
        self._draw()

    def _draw(self):
        self.delete("all")
        s = self._size
        colors = self.COLORS_UP if self._state == "up" else self.COLORS_DOWN

        # Background
        self.create_rectangle(0, 0, s, s, fill=colors["bg"], outline="", width=0)

        # 3D borders
        self.create_line(0, 0, s - 1, 0, fill=colors["top"], width=2)       # top
        self.create_line(0, 0, 0, s - 1, fill=colors["left"], width=2)      # left
        self.create_line(0, s - 1, s - 1, s - 1, fill=colors["bottom"], width=2)  # bottom
        self.create_line(s - 1, 0, s - 1, s - 1, fill=colors["right"], width=2)  # right

        # Inner corner pixel fill
        self.create_line(0, 1, 1, 1, fill=colors["top"])
        self.create_line(0, 1, 0, 1, fill=colors["top"])
        self.create_line(1, 0, 1, 0, fill=colors["left"])
        self.create_line(s - 2, s - 1, s - 1, s - 1, fill=colors["bottom"])
        self.create_line(s - 1, s - 2, s - 1, s - 2, fill=colors["right"])

        # Content
        if self._state == "down" and self._content is not None:
            self._draw_content()

    def _draw_content(self):
        s = self._size
        if self._content is None:
            return
        tag, val = self._content
        if tag == "num" and val > 0:
            color = NUM_COLORS.get(val, "#000000")
            self.create_text(s / 2, s / 2, text=str(val),
                             font=("微软雅黑", 13, "bold"), fill=color)
        elif tag == "mine":
            self.create_text(s / 2, s / 2, text="💣", font=("微软雅黑", 14))
        elif tag == "flag":
            self.create_text(s / 2, s / 2 + 1, text="🚩", font=("微软雅黑", 12))
        elif tag == "wrong":
            self.create_text(s / 2, s / 2 + 1, text="❌", font=("微软雅黑", 12))
        elif tag == "hit":
            # Red background + mine
            self.create_rectangle(0, 0, s, s, fill="#ff0000", outline="", width=0)
            self.create_text(s / 2, s / 2, text="💣", font=("微软雅黑", 14))

    def set_state(self, state: str, content=None):
        self._state = state
        self._content = content
        self._draw()


# ── Main Application ───────────────────────────────────────

class MinesweeperApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("扫雷")
        self.root.resizable(False, False)
        self.root.configure(bg="#c0c0c0")

        self.level = "初级"
        self.game: MinesweeperGame | None = None
        self.cells: list[list[CellButton]] = []
        self.timer_id: str | None = None
        self.seconds = 0

        self._build_ui()
        self._new_game()

        # Center window
        self.root.update_idletasks()
        self.root.geometry(f"+{(self.root.winfo_screenwidth() - self.root.winfo_width()) // 2}"
                           f"+{(self.root.winfo_screenheight() - self.root.winfo_height()) // 2}")

        self.root.mainloop()

    def _build_ui(self):
        # ── Menu Bar ──
        menubar = tk.Menu(self.root, bg="#c0c0c0", fg="#000000",
                          activebackground="#316ac5", activeforeground="#ffffff")
        game_menu = tk.Menu(menubar, tearoff=0, bg="#c0c0c0", fg="#000000",
                            activebackground="#316ac5", activeforeground="#ffffff")
        game_menu.add_command(label="初级 (9×9, 10雷)", command=lambda: self._set_level("初级"))
        game_menu.add_command(label="中级 (16×16, 40雷)", command=lambda: self._set_level("中级"))
        game_menu.add_command(label="高级 (16×30, 99雷)", command=lambda: self._set_level("高级"))
        game_menu.add_separator()
        game_menu.add_command(label="重新开始  F2", command=self._new_game)
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="游戏", menu=game_menu)
        help_menu = tk.Menu(menubar, tearoff=0, bg="#c0c0c0", fg="#000000",
                            activebackground="#316ac5", activeforeground="#ffffff")
        help_menu.add_command(label="关于", command=self._show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)
        self.root.config(menu=menubar)

        # ── Top Frame (header) ──
        header = tk.Frame(self.root, bg="#c0c0c0", bd=0)
        header.pack(padx=8, pady=(8, 0))

        # Mine counter
        self.mine_var = tk.StringVar(value="010")
        mine_label = tk.Label(header, textvariable=self.mine_var,
                              font=("Consolas", 20, "bold"),
                              fg="#ff0000", bg="#000000",
                              padx=8, pady=2,
                              relief=tk.SUNKEN, bd=2)
        mine_label.pack(side=tk.LEFT, padx=4)

        # Face button (restart)
        self.face_btn = tk.Label(header, text="🙂", font=("微软雅黑", 22),
                                 bg="#c0c0c0", relief=tk.RAISED, bd=3,
                                 padx=4, pady=0, cursor="hand2")
        self.face_btn.pack(side=tk.LEFT, padx=20)
        self.face_btn.bind("<Button-1>", lambda e: self._new_game())

        # Timer
        self.timer_var = tk.StringVar(value="000")
        timer_label = tk.Label(header, textvariable=self.timer_var,
                               font=("Consolas", 20, "bold"),
                               fg="#ff0000", bg="#000000",
                               padx=8, pady=2,
                               relief=tk.SUNKEN, bd=2)
        timer_label.pack(side=tk.LEFT, padx=4)

        # ── Board Frame ──
        self.board_frame = tk.Frame(self.root, bg="#c0c0c0", bd=0)
        self.board_frame.pack(padx=8, pady=8)

        # ── Bottom difficulty buttons ──
        btn_frame = tk.Frame(self.root, bg="#c0c0c0")
        btn_frame.pack(pady=(0, 10))

    def _set_level(self, level: str):
        if self.level == level and self.game is not None:
            return
        self.level = level
        self._new_game()

    def _new_game(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.seconds = 0
        self.timer_var.set("000")

        rows, cols, mines = LEVELS[self.level]
        self.game = MinesweeperGame(rows, cols, mines)
        self.face_btn.config(text="🙂")
        self._update_mine_counter()
        self._build_board()

    def _build_board(self):
        for widget in self.board_frame.winfo_children():
            widget.destroy()
        self.cells = []

        rows, cols = self.game.rows, self.game.cols

        for r in range(rows):
            row_cells = []
            for c in range(cols):
                cell = CellButton(self.board_frame, size=CELL_SIZE, cursor="hand2")
                cell.grid(row=r, column=c)
                cell.bind("<Button-1>", lambda e, rr=r, cc=c: self._on_left_click(rr, cc))
                cell.bind("<Button-3>", lambda e, rr=r, cc=c: self._on_right_click(rr, cc))
                cell.bind("<Button-2>", lambda e, rr=r, cc=c: self._on_middle_click(rr, cc))
                cell.bind("<Double-Button-1>", lambda e, rr=r, cc=c: self._on_double_click(rr, cc))
                row_cells.append(cell)
            self.cells.append(row_cells)

        # Recalculate window size
        w = cols * CELL_SIZE
        h = rows * CELL_SIZE
        self.board_frame.config(width=w, height=h)
        self.root.update_idletasks()

    def _on_left_click(self, r: int, c: int):
        if self.game.game_over:
            return
        cell_data = self.game.board[r][c]
        if cell_data["flagged"] or cell_data["revealed"]:
            return

        if not self.game.started:
            self.game.started = True
            self.game.place_mines(r, c)
            self._start_timer()

        self.game.reveal(r, c)
        self._refresh_display()

        if self.game.game_over:
            self._game_lost(r, c)
        elif self.game.check_win():
            self._game_won()

    def _on_right_click(self, r: int, c: int):
        if self.game.game_over:
            return
        if self.game.board[r][c]["revealed"]:
            return

        if not self.game.started:
            self.game.started = True
            self._start_timer()

        self.game.toggle_flag(r, c)
        self._update_mine_counter()
        self._refresh_display()

        if self.game.check_win():
            self._game_won()

    def _on_middle_click(self, r: int, c: int):
        """Middle-click chord (some mice)."""
        self._do_chord(r, c)

    def _on_double_click(self, r: int, c: int):
        """Double-click chord."""
        self._do_chord(r, c)

    def _do_chord(self, r: int, c: int):
        if self.game.game_over or not self.game.started:
            return
        self.game.chord(r, c)
        self._refresh_display()

        if self.game.game_over:
            # Find the mine that was hit
            for rr in range(self.game.rows):
                for cc in range(self.game.cols):
                    if self.game.board[rr][cc]["revealed"] and self.game.board[rr][cc]["mine"]:
                        self._game_lost(rr, cc)
                        return
        elif self.game.check_win():
            self._game_won()

    def _refresh_display(self):
        """Sync all cells to game state."""
        for r in range(self.game.rows):
            for c in range(self.game.cols):
                data = self.game.board[r][c]
                cell = self.cells[r][c]
                if data["revealed"]:
                    if data["mine"]:
                        cell.set_state("down", ("mine", None))
                    else:
                        cell.set_state("down", ("num", data["adjacent"]))
                elif data["flagged"]:
                    cell.set_state("up", ("flag", None))
                else:
                    cell.set_state("up")

    def _game_lost(self, hit_r: int, hit_c: int):
        self._stop_timer()
        self.face_btn.config(text="😵")
        # Show all mines
        for r in range(self.game.rows):
            for c in range(self.game.cols):
                data = self.game.board[r][c]
                if data["mine"] and not data["flagged"]:
                    data["revealed"] = True
                if data["flagged"] and not data["mine"]:
                    self.cells[r][c].set_state("down", ("wrong", None))
        self.cells[hit_r][hit_c].set_state("down", ("hit", None))
        self._refresh_display()

    def _game_won(self):
        self._stop_timer()
        self.face_btn.config(text="😎")
        self._update_mine_counter()
        self._refresh_display()

    def _start_timer(self):
        self._stop_timer()
        self._tick()

    def _tick(self):
        self.seconds += 1
        if self.seconds > 999:
            self.seconds = 999
        self.timer_var.set(f"{self.seconds:03d}")
        self.timer_id = self.root.after(1000, self._tick)

    def _stop_timer(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def _update_mine_counter(self):
        val = self.game.mine_count - self.game.flags_placed
        if val < 0:
            self.mine_var.set(f"-{abs(val):02d}")
        else:
            self.mine_var.set(f"{val:03d}")

    def _show_about(self):
        messagebox.showinfo("关于扫雷",
            "扫雷 - 经典桌面小游戏\n\n"
            "左键：翻开格子\n"
            "右键：插旗/取消旗子\n"
            "双击数字格：当周围旗子数等于数字时快速翻开\n"
            "F2：重新开始\n\n"
            "Copyright © 2026",
        )


if __name__ == "__main__":
    MinesweeperApp()
