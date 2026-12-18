import tkinter as tk
from typing import List, Optional, Sequence, Tuple

Position = Tuple[int, int]


LIGHT_SQUARE = "#EEEED2"
DARK_SQUARE = "#769656"
VISITED_LIGHT = "#F6F669"
VISITED_DARK = "#BACA2B"
PATH_COLOR = "#C0392B"
START_COLOR = "#2E86DE"
KNIGHT_COLOR = "#111111"
NUMBER_COLOR = "#222222"
BACKGROUND = "#1E2329"


class ChessBoardCanvas(tk.Canvas):


    MARGIN = 26  

    def __init__(self, master, n: int = 8, **kwargs) -> None:
        kwargs.setdefault("background", BACKGROUND)
        kwargs.setdefault("highlightthickness", 0)
        super().__init__(master, **kwargs)
        self.n = n
        self.path: List[Position] = []
        self.shown_steps = 0
        self.start: Optional[Position] = None
        self.cell_size = 40
        self.offset_x = self.MARGIN
        self.offset_y = self.MARGIN
        self.bind("<Configure>", lambda _event: self.redraw())

  
    def _compute_geometry(self) -> None:

        width = max(self.winfo_width(), 100)
        height = max(self.winfo_height(), 100)
        usable = min(width, height) - 2 * self.MARGIN
        self.cell_size = max(usable // max(self.n, 1), 8)
        board_pixels = self.cell_size * self.n
        self.offset_x = (width - board_pixels) // 2
        self.offset_y = (height - board_pixels) // 2

    def cell_bounds(self, row: int, col: int) -> Tuple[int, int, int, int]:
   
        x1 = self.offset_x + col * self.cell_size
        y1 = self.offset_y + row * self.cell_size
        return x1, y1, x1 + self.cell_size, y1 + self.cell_size

    def cell_center(self, row: int, col: int) -> Tuple[float, float]:

        x1, y1, x2, y2 = self.cell_bounds(row, col)
        return (x1 + x2) / 2, (y1 + y2) / 2

    def position_at(self, x: float, y: float) -> Optional[Position]:
 
        col = int((x - self.offset_x) // self.cell_size)
        row = int((y - self.offset_y) // self.cell_size)
        if 0 <= row < self.n and 0 <= col < self.n \
                and x >= self.offset_x and y >= self.offset_y:
            return row, col
        return None

    def set_board_size(self, n: int) -> None:
  
        self.n = n
        self.clear_path()

    def set_start(self, start: Optional[Position]) -> None:
        
        self.start = start
        self.redraw()

    def set_path(self, path: Sequence[Position], shown_steps: int = 0) -> None:
        
        self.path = list(path)
        self.shown_steps = shown_steps
        self.redraw()

    def show_steps(self, shown_steps: int) -> None:
       
        self.shown_steps = max(0, min(shown_steps, len(self.path)))
        self.redraw()

    def clear_path(self) -> None:
       
        self.path = []
        self.shown_steps = 0
        self.redraw()


    def redraw(self) -> None:
        
        self.delete("all")
        self._compute_geometry()
        visible = self.path[:self.shown_steps]
        order = {square: step for step, square in enumerate(visible, 1)}
        self._draw_squares(order)
        self._draw_coordinates()
        self._draw_path_lines(visible)
        self._draw_numbers(order)
        if visible:
            self._draw_knight(*visible[-1])
        elif self.start is not None:
            self._draw_knight(*self.start, ghost=True)

    def _draw_squares(self, order) -> None:
       
        for row in range(self.n):
            for col in range(self.n):
                is_light = (row + col) % 2 == 0
                if (row, col) in order:
                    color = VISITED_LIGHT if is_light else VISITED_DARK
                else:
                    color = LIGHT_SQUARE if is_light else DARK_SQUARE
                self.create_rectangle(*self.cell_bounds(row, col),
                                      fill=color, outline="")
        start = self.path[0] if self.path else self.start
        if start is not None and 0 <= start[0] < self.n \
                and 0 <= start[1] < self.n:
            self.create_rectangle(*self.cell_bounds(*start),
                                  outline=START_COLOR, width=3)

    def _draw_coordinates(self) -> None:
        
        if self.cell_size < 12:
            return
        font = ("Segoe UI", max(7, min(11, self.cell_size // 3)))
        for index in range(self.n):
            x, _ = self.cell_center(0, index)
            _, y = self.cell_center(index, 0)
            self.create_text(x, self.offset_y - 11, text=str(index),
                             fill="#AAB2BD", font=font)
            self.create_text(self.offset_x - 12, y, text=str(index),
                             fill="#AAB2BD", font=font)

    def _draw_path_lines(self, visible: Sequence[Position]) -> None:
       
        if len(visible) < 2:
            return
        width = max(1, self.cell_size // 14)
        points = []
        for row, col in visible:
            points.extend(self.cell_center(row, col))
        self.create_line(*points, fill=PATH_COLOR, width=width,
                         capstyle=tk.ROUND, joinstyle=tk.ROUND)

    def _draw_numbers(self, order) -> None:
        
        if self.cell_size < 14:
            return
        font_size = max(6, min(16, self.cell_size // 3))
        for (row, col), step in order.items():
            x, y = self.cell_center(row, col)
            self.create_text(x, y + self.cell_size * 0.28, text=str(step),
                             fill=NUMBER_COLOR,
                             font=("Segoe UI", font_size - 1, "bold"))

    def _draw_knight(self, row: int, col: int, ghost: bool = False) -> None:
        
        x, y = self.cell_center(row, col)
        size = max(8, int(self.cell_size * 0.55))
        self.create_text(x, y - self.cell_size * 0.06, text="♞",
                         fill="#7F8C8D" if ghost else KNIGHT_COLOR,
                         font=("Segoe UI Symbol", size))
