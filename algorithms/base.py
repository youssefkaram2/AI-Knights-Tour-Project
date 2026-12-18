import threading
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional

from utils.knight_moves import Position
from utils.performance import Timer, count_visited_squares
from utils.validation import (known_impossibility, validate_board_size,
                              validate_solution, validate_start_position)

# A progress callback receives a dictionary such as
# {"generation": 12, "best_fitness": 50, "max_fitness": 63}.
ProgressCallback = Callable[[Dict[str, Any]], None]


@dataclass
class SolverResult:
    """
    Consistent result format returned by every algorithm.

    Attributes:
        algorithm: Display name of the algorithm.
        board_size: N.
        start: Starting square.
        success: True only if ``solution`` passed the shared validator.
        solution: The complete tour (list of positions) or ``None``.
        best_path: Best (partial) path found. Equals ``solution`` on success,
            otherwise the longest legal knight walk discovered, which the GUI
            may show clearly labelled as *partial*.
        execution_time: Measured wall-clock seconds.
        visited_squares: Squares visited by a legal knight walk.
        fitness / max_fitness: Legal transitions (GA/MA only).
        generations: Generations run (GA/MA only).
        message: Human readable explanation of the outcome.
        stats: Extra algorithm-specific statistics.
    """

    algorithm: str
    board_size: int
    start: Position
    success: bool = False
    solution: Optional[List[Position]] = None
    best_path: List[Position] = field(default_factory=list)
    execution_time: float = 0.0
    visited_squares: int = 0
    fitness: Optional[int] = None
    max_fitness: Optional[int] = None
    generations: Optional[int] = None
    message: str = ""
    stats: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Plain dictionary version (used for comparison tables)."""
        return asdict(self)


@dataclass
class SearchOutcome:
    """What a subclass's ``_search()`` hands back to the template method."""

    solution: Optional[List[Position]]
    best_path: List[Position]
    message: str = ""
    fitness: Optional[int] = None
    max_fitness: Optional[int] = None
    generations: Optional[int] = None
    stats: Dict[str, Any] = field(default_factory=dict)


class KnightTourSolver(ABC):
    """
    Abstract base class for Knight's Tour algorithms.

    Args:
        n: Board size.
        start: Starting square ``(row, col)``.
        progress_callback: Optional function called periodically with
            progress information (called from the worker thread, so GUI code
            must forward it to the main thread).
        stop_event: Optional ``threading.Event``; when set, the search stops
            early and reports that it was cancelled.
    """

    #: Display name, overridden by subclasses.
    name = "Abstract solver"
    #: Whether the algorithm reports GA-style fitness/generations.
    uses_generations = False
    #: If True, the solver still searches on boards that are known to have
    #: no tour (e.g. Backtracking *proves* it exhaustively on N <= 4).
    search_known_impossible = False

    def __init__(self, n: int, start: Position,
                 progress_callback: Optional[ProgressCallback] = None,
                 stop_event: Optional[threading.Event] = None) -> None:
        self.n = validate_board_size(n)
        self.start = validate_start_position(start[0], start[1], self.n)
        self.progress_callback = progress_callback
        self.stop_event = stop_event or threading.Event()

    # ------------------------------------------------------------------ API
    def solve(self) -> SolverResult:
        """Run the algorithm and return a validated :class:`SolverResult`."""
        result = SolverResult(algorithm=self.name, board_size=self.n,
                              start=self.start)
        if self.uses_generations:
            result.max_fitness = self.n * self.n - 1

        with Timer() as timer:
            outcome = self._run_with_special_cases()
        result.execution_time = timer.elapsed

        result.best_path = list(outcome.best_path or [])
        result.fitness = outcome.fitness
        if outcome.max_fitness is not None:
            result.max_fitness = outcome.max_fitness
        result.generations = outcome.generations
        result.stats = outcome.stats
        result.visited_squares = count_visited_squares(result.best_path)

        # The shared validator is the single source of truth for success.
        if outcome.solution is not None:
            is_valid, reason = validate_solution(outcome.solution, self.n,
                                                 self.start)
            if is_valid:
                result.success = True
                result.solution = list(outcome.solution)
                result.best_path = list(outcome.solution)
                result.visited_squares = self.n * self.n
                result.message = outcome.message or "Complete tour found."
            else:
                result.message = ("Algorithm returned an invalid tour and it "
                                  f"was rejected: {reason}")
        else:
            result.message = outcome.message or "No complete tour found."
        return result

    # ------------------------------------------------------------ internals
    def _run_with_special_cases(self) -> SearchOutcome:
        """Handle N = 1 and known-impossible boards before searching."""
        if self.n == 1:
            return SearchOutcome(
                solution=[self.start], best_path=[self.start],
                message="Trivial case: a 1x1 board is already toured.",
                fitness=0 if self.uses_generations else None,
                max_fitness=0 if self.uses_generations else None,
                generations=0 if self.uses_generations else None)

        reason = known_impossibility(self.n, self.start)
        if reason and not self.should_search_known_impossible():
            return SearchOutcome(
                solution=None, best_path=[self.start],
                message=reason + " Search skipped.",
                fitness=0 if self.uses_generations else None,
                generations=0 if self.uses_generations else None,
                stats={"known_impossible": True})

        outcome = self._search()
        if reason and outcome.solution is None:
            outcome.message = f"{outcome.message} ({reason})".strip()
            outcome.stats["known_impossible"] = True
        return outcome

    def should_search_known_impossible(self) -> bool:
        """Whether to search even though theory says no tour exists."""
        return self.search_known_impossible

    def _report_progress(self, **info: Any) -> None:
        """Send progress to the callback, never letting it crash the search."""
        if self.progress_callback is None:
            return
        try:
            self.progress_callback(dict(info, algorithm=self.name))
        except Exception:  # pragma: no cover - defensive: GUI errors
            pass

    def is_cancelled(self) -> bool:
        """True if the user requested the search to stop."""
        return self.stop_event.is_set()

    @abstractmethod
    def _search(self) -> SearchOutcome:
        """Algorithm-specific search. Must be implemented by subclasses."""
