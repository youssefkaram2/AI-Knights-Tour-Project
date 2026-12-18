import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

from algorithms import ALGORITHMS, create_solver
from algorithms.base import SolverResult
from utils.performance import collect_statistics, format_seconds
from utils.validation import (MAX_BOARD_SIZE, ValidationError,
                              validate_board_size, validate_ga_parameters,
                              validate_positive_float, validate_positive_int,
                              validate_probability, validate_solution,
                              validate_start_position)
from visualization.animation import PathAnimator
from visualization.board import ChessBoardCanvas

APP_TITLE = "Knight's Tour Problem Solver"
SUBTITLE = "Backtracking  •  Genetic Algorithm  •  Memetic Algorithm"

BG = "#1E2329"
PANEL = "#272D35"
TEXT = "#E8ECEF"
MUTED = "#9AA5B1"
ACCENT = "#4CAF50"
DANGER = "#E74C3C"
WARNING = "#F39C12"


class KnightTourApp:

    POLL_MS = 60

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(APP_TITLE)
        self.root.configure(background=BG)
        self.root.minsize(1100, 680)

        self.message_queue: "queue.Queue[tuple]" = queue.Queue()
        self.worker: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.last_result: Optional[SolverResult] = None
        self.comparison_results: List[SolverResult] = []

        self._create_variables()
        self._configure_style()
        self._build_layout()

        self.animator = PathAnimator(self.board,
                                     on_step=self._on_animation_step,
                                     on_finish=self._on_animation_finish)
        self.animator.set_speed(self.speed_var.get())
        self._on_algorithm_changed()
        self._apply_board_inputs(silent=True)
        self.root.after(self.POLL_MS, self._poll_queue)

    def _create_variables(self) -> None:
        self.size_var = tk.StringVar(value="8")
        self.row_var = tk.StringVar(value="0")
        self.col_var = tk.StringVar(value="0")
        self.algorithm_var = tk.StringVar(value="Backtracking")
        self.warnsdorff_var = tk.BooleanVar(value=True)
        self.bt_time_var = tk.StringVar(value="30")
        self.population_var = tk.StringVar(value="100")
        self.mutation_var = tk.StringVar(value="0.2")
        self.generations_var = tk.StringVar(value="500")
        self.ga_time_var = tk.StringVar(value="60")
        self.ls_rate_var = tk.StringVar(value="1.0")
        self.ls_iter_var = tk.StringVar(value="200")
        self.seed_var = tk.StringVar(value="")
        self.speed_var = tk.DoubleVar(value=150)
        self.status_var = tk.StringVar(value="Ready")
        self.stat_vars = {key: tk.StringVar(value="—") for key in (
            "algorithm", "time", "move", "visited", "fitness",
            "generations", "progress")}
        self.message_var = tk.StringVar(
            value="Choose a board size, a start square and an algorithm, "
                  "then press Solve. Tip: click a square to set the start.")

    def _configure_style(self) -> None:
        """Modern flat ttk theme."""
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=PANEL, foreground=TEXT,
                        fieldbackground="#323A44", font=("Segoe UI", 10))
        style.configure("TFrame", background=PANEL)
        style.configure("Root.TFrame", background=BG)
        style.configure("TLabel", background=PANEL, foreground=TEXT)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Title.TLabel", background=BG, foreground=TEXT,
                        font=("Segoe UI", 18, "bold"))
        style.configure("Subtitle.TLabel", background=BG, foreground=MUTED,
                        font=("Segoe UI", 10))
        style.configure("Section.TLabel", foreground=ACCENT,
                        font=("Segoe UI", 11, "bold"))
        style.configure("Value.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("TLabelframe", background=PANEL, foreground=TEXT)
        style.configure("TLabelframe.Label", background=PANEL,
                        foreground=ACCENT, font=("Segoe UI", 10, "bold"))
        style.configure("TCheckbutton", background=PANEL, foreground=TEXT)
        style.map("TCheckbutton", background=[("active", PANEL)])
        style.configure("TEntry", foreground="#FFFFFF",
                        insertcolor="#FFFFFF")
        style.configure("TSpinbox", foreground="#FFFFFF", arrowsize=12)
        style.configure("TCombobox", foreground="#FFFFFF")
        style.configure("TButton", padding=(10, 6), background="#3A4450",
                        foreground=TEXT, borderwidth=0)
        style.map("TButton", background=[("active", "#4A5664"),
                                         ("disabled", "#2E353E")],
                  foreground=[("disabled", "#66707A")])
        style.configure("Accent.TButton", background=ACCENT,
                        foreground="#FFFFFF", font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#43A047"),
                                                ("disabled", "#2E4A30")])
        style.configure("Danger.TButton", background="#8E2B22",
                        foreground="#FFFFFF")
        style.map("Danger.TButton", background=[("active", DANGER),
                                                ("disabled", "#3A2826")])
        style.configure("Treeview", background="#2E353E",
                        fieldbackground="#2E353E", foreground=TEXT,
                        rowheight=26)
        style.configure("Treeview.Heading", background="#3A4450",
                        foreground=TEXT, font=("Segoe UI", 10, "bold"))
        style.configure("Horizontal.TScale", background=PANEL)

    def _build_layout(self) -> None:
        container = ttk.Frame(self.root, style="Root.TFrame", padding=12)
        container.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(container, style="Root.TFrame")
        header.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(header, text="♞  " + APP_TITLE,
                  style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(header, text=SUBTITLE,
                  style="Subtitle.TLabel").pack(anchor=tk.W)

        body = ttk.Frame(container, style="Root.TFrame")
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self._build_controls(body)
        self._build_board_area(body)
        self._build_stats(body)
 
    def _build_controls(self, parent) -> None:
        panel = ttk.Frame(parent, padding=14)
        panel.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        ttk.Label(panel, text="Problem", style="Section.TLabel").pack(
            anchor=tk.W, pady=(0, 6))
        grid = ttk.Frame(panel)
        grid.pack(fill=tk.X)
        ttk.Label(grid, text=f"Board size N (1–{MAX_BOARD_SIZE})").grid(
            row=0, column=0, sticky=tk.W, pady=3)
        size_box = ttk.Spinbox(grid, from_=1, to=MAX_BOARD_SIZE, width=7,
                               textvariable=self.size_var,
                               command=lambda: self._apply_board_inputs(True))
        size_box.grid(row=0, column=1, sticky=tk.E, pady=3)
        size_box.bind("<Return>", lambda _e: self._apply_board_inputs())
        size_box.bind("<FocusOut>", lambda _e: self._apply_board_inputs(True))

        ttk.Label(grid, text="Starting row").grid(row=1, column=0,
                                                  sticky=tk.W, pady=3)
        row_entry = ttk.Entry(grid, width=9, textvariable=self.row_var)
        row_entry.grid(row=1, column=1, sticky=tk.E, pady=3)
        ttk.Label(grid, text="Starting column").grid(row=2, column=0,
                                                     sticky=tk.W, pady=3)
        col_entry = ttk.Entry(grid, width=9, textvariable=self.col_var)
        col_entry.grid(row=2, column=1, sticky=tk.E, pady=3)
        for entry in (row_entry, col_entry):
            entry.bind("<Return>", lambda _e: self._apply_board_inputs())
            entry.bind("<FocusOut>", lambda _e: self._apply_board_inputs(True))
        grid.columnconfigure(0, weight=1)

        ttk.Label(panel, text="Algorithm", style="Section.TLabel").pack(
            anchor=tk.W, pady=(14, 6))
        combo = ttk.Combobox(panel, textvariable=self.algorithm_var,
                             values=list(ALGORITHMS), state="readonly")
        combo.pack(fill=tk.X)
        combo.bind("<<ComboboxSelected>>",
                   lambda _e: self._on_algorithm_changed())

        # Algorithm-specific configuration frames.
        self.config_holder = ttk.Frame(panel)
        self.config_holder.pack(fill=tk.X, pady=(8, 0))
        self.bt_frame = self._build_bt_config(self.config_holder)
        self.ga_frame = self._build_ga_config(self.config_holder)

        buttons = ttk.Frame(panel)
        buttons.pack(fill=tk.X, pady=(16, 0))
        self.solve_button = ttk.Button(buttons, text="▶  Solve",
                                       style="Accent.TButton",
                                       command=self.solve)
        self.solve_button.pack(fill=tk.X, pady=3)
        self.compare_button = ttk.Button(buttons,
                                         text="≡  Compare all algorithms",
                                         command=self.compare_all)
        self.compare_button.pack(fill=tk.X, pady=3)
        self.stop_button = ttk.Button(buttons, text="■  Stop",
                                      style="Danger.TButton",
                                      command=self.stop, state=tk.DISABLED)
        self.stop_button.pack(fill=tk.X, pady=3)
        self.reset_button = ttk.Button(buttons, text="↺  Reset",
                                       command=self.reset)
        self.reset_button.pack(fill=tk.X, pady=3)

    def _labeled_entry(self, parent, row: int, text: str,
                       variable: tk.Variable) -> ttk.Entry:
        ttk.Label(parent, text=text).grid(row=row, column=0, sticky=tk.W,
                                          pady=2)
        entry = ttk.Entry(parent, width=9, textvariable=variable)
        entry.grid(row=row, column=1, sticky=tk.E, pady=2)
        parent.columnconfigure(0, weight=1)
        return entry

    def _build_bt_config(self, parent) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text=" Backtracking options ",
                               padding=8)
        ttk.Checkbutton(frame, text="Use Warnsdorff heuristic",
                        variable=self.warnsdorff_var).grid(
            row=0, column=0, columnspan=2, sticky=tk.W, pady=2)
        self._labeled_entry(frame, 1, "Time limit (s)", self.bt_time_var)
        ttk.Label(frame, text="Without Warnsdorff, plain backtracking\n"
                              "is exponential: N ≥ 7 may hit the limit.",
                  style="Muted.TLabel", font=("Segoe UI", 8)).grid(
            row=2, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
        return frame

    def _build_ga_config(self, parent) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text=" Evolutionary options ",
                               padding=8)
        self._labeled_entry(frame, 0, "Population size", self.population_var)
        self._labeled_entry(frame, 1, "Mutation rate (0–1)",
                            self.mutation_var)
        self._labeled_entry(frame, 2, "Max generations", self.generations_var)
        self._labeled_entry(frame, 3, "Time limit (s)", self.ga_time_var)
        self._labeled_entry(frame, 4, "Random seed (optional)", self.seed_var)
        self.ma_widgets = [
            ttk.Separator(frame),
            ttk.Label(frame, text="Memetic local search",
                      style="Muted.TLabel"),
        ]
        self.ma_widgets[0].grid(row=5, column=0, columnspan=2, sticky="ew",
                                pady=6)
        self.ma_widgets[1].grid(row=6, column=0, columnspan=2, sticky=tk.W)
        self._labeled_entry(frame, 7, "Local search rate", self.ls_rate_var)
        self._labeled_entry(frame, 8, "Hill-climb steps", self.ls_iter_var)
     
        self.ma_widgets = [widget for widget in frame.grid_slaves()
                           if int(widget.grid_info()["row"]) >= 5]
        return frame

    def _build_board_area(self, parent) -> None:
        area = ttk.Frame(parent, padding=10)
        area.grid(row=0, column=1, sticky="nsew")
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)

        self.board = ChessBoardCanvas(area, n=8, width=620, height=620)
        self.board.grid(row=0, column=0, sticky="nsew")
        self.board.bind("<Button-1>", self._on_board_click)

        controls = ttk.Frame(area)
        controls.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        self.play_button = ttk.Button(controls, text="▶ Play",
                                      command=self._toggle_play, width=9)
        self.anim_buttons = [
            ttk.Button(controls, text="⏮", width=4,
                       command=lambda: self.animator.load(self.animator.path)),
            ttk.Button(controls, text="◀", width=4,
                       command=lambda: self.animator.step_backward()),
            self.play_button,
            ttk.Button(controls, text="▶|", width=4,
                       command=lambda: self.animator.step_forward()),
            ttk.Button(controls, text="⏭", width=4,
                       command=lambda: self.animator.show_all()),
        ]
        for column, button in enumerate(self.anim_buttons):
            button.grid(row=0, column=column, padx=2)
        ttk.Label(controls, text="Speed").grid(row=0, column=6,
                                               padx=(18, 6))
        # Slider shows "faster" to the right, so invert the delay.
        self.speed_scale = ttk.Scale(
            controls, from_=1000, to=10, orient=tk.HORIZONTAL, length=180,
            variable=self.speed_var,
            command=lambda value: self.animator.set_speed(float(value)))
        self.speed_scale.grid(row=0, column=7, sticky="ew")
        controls.columnconfigure(7, weight=1)
        self._set_animation_enabled(False)

    def _build_stats(self, parent) -> None:
        panel = ttk.Frame(parent, padding=14, width=290)
        panel.grid(row=0, column=2, sticky="ns", padx=(10, 0))
        panel.grid_propagate(False)
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Result", style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky=tk.W)
        self.status_label = ttk.Label(panel, textvariable=self.status_var,
                                      style="Status.TLabel", wraplength=260)
        self.status_label.grid(row=1, column=0, columnspan=2, sticky=tk.W,
                               pady=(4, 10))

        rows = [("Algorithm", "algorithm"), ("Execution time", "time"),
                ("Current move", "move"), ("Visited squares", "visited"),
                ("Fitness", "fitness"), ("Generations", "generations"),
                ("Live progress", "progress")]
        for index, (label, key) in enumerate(rows, start=2):
            ttk.Label(panel, text=label, style="Muted.TLabel").grid(
                row=index, column=0, sticky=tk.W, pady=3)
            ttk.Label(panel, textvariable=self.stat_vars[key],
                      style="Value.TLabel", wraplength=150,
                      justify=tk.RIGHT).grid(row=index, column=1,
                                             sticky=tk.E, pady=3)

        ttk.Separator(panel).grid(row=10, column=0, columnspan=2,
                                  sticky="ew", pady=10)
        ttk.Label(panel, text="Details", style="Section.TLabel").grid(
            row=11, column=0, columnspan=2, sticky=tk.W)
        ttk.Label(panel, textvariable=self.message_var, wraplength=260,
                  justify=tk.LEFT).grid(row=12, column=0, columnspan=2,
                                        sticky=tk.W, pady=(4, 0))

    def _on_algorithm_changed(self) -> None:
        """Show only the configuration relevant to the chosen algorithm."""
        algorithm = self.algorithm_var.get()
        self.bt_frame.pack_forget()
        self.ga_frame.pack_forget()
        if algorithm == "Backtracking":
            self.bt_frame.pack(fill=tk.X)
        else:
            self.ga_frame.pack(fill=tk.X)
            show_ma = algorithm == "Memetic Algorithm"
            for widget in self.ma_widgets:
                if show_ma:
                    widget.grid()          
                else:
                    widget.grid_remove()

            if show_ma and self.population_var.get() == "100":
                self.population_var.set("50")
                self.generations_var.set("200")
            elif not show_ma and self.population_var.get() == "50":
                self.population_var.set("100")
                self.generations_var.set("500")

    def _read_problem(self):
        """Validate board size and start square from the inputs."""
        n = validate_board_size(self.size_var.get())
        start = validate_start_position(self.row_var.get(),
                                        self.col_var.get(), n)
        return n, start

    def _apply_board_inputs(self, silent: bool = False) -> bool:
        """Redraw the empty board when size/start change."""
        if self.worker is not None and self.worker.is_alive():
            return False
        try:
            n, start = self._read_problem()
        except ValidationError as error:
            if not silent:
                messagebox.showerror("Invalid input", str(error),
                                     parent=self.root)
            return False
        if n != self.board.n or self.board.path:
            self.animator.reset()
            self.board.set_board_size(n)
            self._set_animation_enabled(False)
        self.board.set_start(start)
        return True

    def _on_board_click(self, event) -> None:
    
        if self.worker is not None and self.worker.is_alive():
            return
        square = self.board.position_at(event.x, event.y)
        if square is None:
            return
        self.row_var.set(str(square[0]))
        self.col_var.set(str(square[1]))
        self.animator.reset()
        self.board.clear_path()
        self._set_animation_enabled(False)
        self.board.set_start(square)
        self.stat_vars["move"].set("—")

    def _algorithm_options(self, algorithm: str) -> Dict[str, Any]:
        if algorithm == "Backtracking":
            return {"use_warnsdorff": self.warnsdorff_var.get(),
                    "time_limit": validate_positive_float(
                        self.bt_time_var.get(), "Time limit")}
        params = validate_ga_parameters(self.population_var.get(),
                                        self.mutation_var.get(),
                                        self.generations_var.get())
        options = {"population_size": params["population_size"],
                   "mutation_rate": params["mutation_rate"],
                   "max_generations": params["max_generations"],
                   "time_limit": validate_positive_float(
                       self.ga_time_var.get(), "Time limit")}
        seed_text = self.seed_var.get().strip()
        if seed_text:
            options["seed"] = validate_positive_int(seed_text, "Random seed",
                                                    minimum=0)
        if algorithm == "Memetic Algorithm":
            options["local_search_rate"] = validate_probability(
                self.ls_rate_var.get(), "Local search rate")
            options["local_search_iterations"] = validate_positive_int(
                self.ls_iter_var.get(), "Hill-climb steps")
        return options

    def _comparison_options(self) -> Dict[str, Dict[str, Any]]:

        bt = self._algorithm_options("Backtracking")
        params = validate_ga_parameters(self.population_var.get(),
                                        self.mutation_var.get(),
                                        self.generations_var.get())
        shared = {"population_size": params["population_size"],
                  "mutation_rate": params["mutation_rate"],
                  "max_generations": params["max_generations"],
                  "time_limit": validate_positive_float(
                      self.ga_time_var.get(), "Time limit")}
        seed_text = self.seed_var.get().strip()
        if seed_text:
            shared["seed"] = validate_positive_int(seed_text, "Random seed",
                                                   minimum=0)
        ma = dict(shared,
                  local_search_rate=validate_probability(
                      self.ls_rate_var.get(), "Local search rate"),
                  local_search_iterations=validate_positive_int(
                      self.ls_iter_var.get(), "Hill-climb steps"))
        return {"Backtracking": bt, "Genetic Algorithm": dict(shared),
                "Memetic Algorithm": ma}

    def solve(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            return
        algorithm = self.algorithm_var.get()
        try:
            n, start = self._read_problem()
            options = self._algorithm_options(algorithm)
            self.stop_event = threading.Event()
            solver = create_solver(
                algorithm, n, start,
                progress_callback=self._progress_from_worker,
                stop_event=self.stop_event, **options)
        except (ValidationError, ValueError) as error:
            messagebox.showerror("Invalid input", str(error), parent=self.root)
            return

        self._prepare_run(n, start, f"Running {solver.name}…")
        self.stat_vars["algorithm"].set(solver.name)
        self.worker = threading.Thread(target=self._worker_solve,
                                       args=(solver,), daemon=True)
        self.worker.start()

    def compare_all(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            return
        try:
            n, start = self._read_problem()
            configurations = self._comparison_options()
        except (ValidationError, ValueError) as error:
            messagebox.showerror("Invalid input", str(error), parent=self.root)
            return
        self.stop_event = threading.Event()
        self._prepare_run(n, start, "Comparing all algorithms…")
        self.stat_vars["algorithm"].set("All three")
        self.worker = threading.Thread(
            target=self._worker_compare, args=(n, start, configurations),
            daemon=True)
        self.worker.start()

    def stop(self) -> None:
        self.stop_event.set()
        self.status_var.set("Stopping…")

    def reset(self) -> None:
        self.stop_event.set()
        self.animator.reset()
        self.last_result = None
        for variable in self.stat_vars.values():
            variable.set("—")
        self.status_var.set("Ready")
        self.status_label.configure(foreground=TEXT)
        self.message_var.set("Board reset. Choose your settings and press "
                             "Solve.")
        self.board.clear_path()
        self._set_animation_enabled(False)
        self._apply_board_inputs(silent=True)

    def _progress_from_worker(self, info: Dict[str, Any]) -> None:
        self.message_queue.put(("progress", info))

    def _worker_solve(self, solver) -> None:
        try:
            result = solver.solve()
            self.message_queue.put(("result", result))
        except Exception as error:  
            self.message_queue.put(("error", error))

    def _worker_compare(self, n: int, start, configurations) -> None:
        results = []
        try:
            for algorithm, options in configurations.items():
                if self.stop_event.is_set():
                    break
                self.message_queue.put(("status", f"Comparing: running "
                                                  f"{algorithm}…"))
                solver = create_solver(
                    algorithm, n, start, stop_event=self.stop_event,
                    progress_callback=self._progress_from_worker, **options)
                results.append(solver.solve())
            self.message_queue.put(("comparison", results))
        except Exception as error:
            self.message_queue.put(("error", error))

    def _poll_queue(self) -> None:
        latest_progress = None
        try:
            while True:
                kind, payload = self.message_queue.get_nowait()
                if kind == "progress":
                    latest_progress = payload  
                elif kind == "status":
                    self.status_var.set(payload)
                elif kind == "result":
                    self._finish_run()
                    self._show_result(payload)
                elif kind == "comparison":
                    self._finish_run()
                    self._show_comparison(payload)
                elif kind == "error":
                    self._finish_run()
                    self.status_var.set("Error")
                    messagebox.showerror("Algorithm error", str(payload),
                                         parent=self.root)
        except queue.Empty:
            pass
        if latest_progress is not None and self.worker is not None \
                and self.worker.is_alive():
            self._show_progress(latest_progress)
        self.root.after(self.POLL_MS, self._poll_queue)

    def _prepare_run(self, n: int, start, status: str) -> None:
        self.animator.reset()
        self.board.set_board_size(n)
        self.board.set_start(start)
        for variable in self.stat_vars.values():
            variable.set("—")
        self.status_var.set(status)
        self.status_label.configure(foreground=WARNING)
        self.message_var.set("The algorithm runs in a background thread; "
                             "the window stays responsive. Press Stop to "
                             "cancel.")
        self._set_running(True)

    def _finish_run(self) -> None:
        self._set_running(False)
        self.stat_vars["progress"].set("—")

    def _show_progress(self, info: Dict[str, Any]) -> None:
        if "generation" in info:
            self.stat_vars["progress"].set(
                f"{info.get('algorithm', '')}: gen {info['generation']}, "
                f"best {info['best_fitness']}/{info['max_fitness']}")
            self.stat_vars["generations"].set(str(info["generation"]))
            self.stat_vars["fitness"].set(
                f"{info['best_fitness']} / {info['max_fitness']}")
        elif "nodes" in info:
            self.stat_vars["progress"].set(
                f"{info['nodes']:,} nodes, best depth {info['best_depth']}")

    def _show_result(self, result: SolverResult) -> None:
        self.last_result = result
        n = result.board_size

        valid = result.success and validate_solution(
            result.solution, n, result.start)[0]
        self.stat_vars["algorithm"].set(result.algorithm)
        self.stat_vars["time"].set(format_seconds(result.execution_time))
        self.stat_vars["visited"].set(f"{result.visited_squares} / {n * n}")
        self.stat_vars["fitness"].set(
            "n/a" if result.fitness is None
            else f"{result.fitness} / {result.max_fitness}")
        self.stat_vars["generations"].set(
            "n/a" if result.generations is None else str(result.generations))

        if valid:
            self.status_var.set("✔ Valid complete tour found")
            self.status_label.configure(foreground=ACCENT)
            self.message_var.set(result.message + " Use the controls under "
                                 "the board to replay the moves.")
            path = result.solution
        else:
            self.status_var.set("✘ No complete tour")
            self.status_label.configure(foreground=DANGER)
            path = result.best_path
            extra = ""
            if path and len(path) > 1:
                extra = (f" The board shows the best PARTIAL legal path "
                         f"({len(path)} squares) — it is not a solution.")
            self.message_var.set(result.message + extra)

        if path:
            self.animator.load(path)
            self._set_animation_enabled(len(path) > 1)
            if len(path) > 1:
                self.animator.play()
                self.play_button.configure(text="⏸ Pause")

    def _show_comparison(self, results: List[SolverResult]) -> None:
        self.comparison_results = results
        if not results:
            self.status_var.set("Comparison cancelled")
            return
        self.status_var.set("Comparison finished")
        self.status_label.configure(foreground=ACCENT)
        self.message_var.set("See the comparison window. Double-click a row "
                             "to visualise that algorithm's path.")

        window = tk.Toplevel(self.root)
        window.title("Algorithm comparison")
        window.configure(background=PANEL)
        window.geometry("920x330")
        n = results[0].board_size
        ttk.Label(window, text=f"Comparison on a {n}x{n} board, start "
                               f"{results[0].start}",
                  style="Section.TLabel").pack(anchor=tk.W, padx=12,
                                               pady=(12, 6))
        columns = ("algorithm", "valid", "time", "visited", "fitness",
                   "generations", "message")
        headings = ("Algorithm", "Valid solution", "Execution time",
                    "Visited squares", "Fitness", "Generations", "Notes")
        widths = (190, 100, 110, 115, 90, 95, 360)
        table = ttk.Treeview(window, columns=columns, show="headings",
                             height=len(results))
        for column, heading, width in zip(columns, headings, widths):
            table.heading(column, text=heading)
            table.column(column, width=width,
                         anchor=tk.W if column in ("algorithm", "message")
                         else tk.CENTER)
        rows = collect_statistics([r.to_dict() for r in results])
        for index, row in enumerate(rows):
            fitness = ("n/a" if row["fitness"] is None
                       else f"{row['fitness']}/{row['max_fitness']}")
            generations = ("n/a" if row["generations"] is None
                           else str(row["generations"]))
            table.insert("", tk.END, iid=str(index), values=(
                row["algorithm"], "Yes" if row["success"] else "No",
                format_seconds(row["execution_time"]),
                f"{row['visited_squares']}/{row['total_squares']}",
                fitness, generations, row["message"]))
        table.pack(fill=tk.BOTH, expand=True, padx=12)
        table.bind("<Double-1>", lambda _e: self._load_comparison_row(table))
        note = ttk.Label(
            window, wraplength=880, style="Muted.TLabel",
            text="All times are measured on this run. GA and MA use the "
                 "same population size, mutation rate, generation budget "
                 "and time limit. GA and MA are stochastic: results differ "
                 "between runs unless a seed is set.")
        note.pack(anchor=tk.W, padx=12, pady=10)

    def _load_comparison_row(self, table: ttk.Treeview) -> None:
        selection = table.selection()
        if selection:
            self._show_result(self.comparison_results[int(selection[0])])

    def _toggle_play(self) -> None:
        self.animator.toggle()
        self.play_button.configure(
            text="⏸ Pause" if self.animator.is_playing else "▶ Play")

    def _on_animation_step(self, step: int, total: int) -> None:
        if total == 0:
            self.stat_vars["move"].set("—")
            return
        # Step 1 is the starting square, i.e. move 0.
        self.stat_vars["move"].set(f"{step - 1} / {total - 1}  "
                                   f"(square {step})")
        if not self.animator.is_playing:
            self.play_button.configure(text="▶ Play")

    def _on_animation_finish(self) -> None:
        self.play_button.configure(text="↻ Replay")

    def _set_animation_enabled(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        for button in self.anim_buttons:
            button.configure(state=state)

    def _set_running(self, running: bool) -> None:
        idle = tk.DISABLED if running else tk.NORMAL
        self.solve_button.configure(state=idle)
        self.compare_button.configure(state=idle)
        self.stop_button.configure(state=tk.NORMAL if running
                                   else tk.DISABLED)
