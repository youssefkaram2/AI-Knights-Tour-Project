import sys
import time
from typing import List, Optional, Set

from algorithms.base import KnightTourSolver, SearchOutcome
from utils.knight_moves import Position, count_onward_moves, get_valid_moves


class SearchBudgetExceeded(Exception):
    ""


class BacktrackingSolver(KnightTourSolver):


    name = "Backtracking"
   
    search_known_impossible = True

    def __init__(self, n: int, start: Position, use_warnsdorff: bool = True,
                 time_limit: float = 30.0, max_nodes: int = 50_000_000,
                 progress_callback=None, stop_event=None) -> None:
        super().__init__(n, start, progress_callback, stop_event)
        self.use_warnsdorff = use_warnsdorff
        self.time_limit = time_limit
        self.max_nodes = max_nodes
        if use_warnsdorff:
            self.name = "Backtracking (Warnsdorff)"

        # Search state.
        self.path: List[Position] = []
        self.visited: Set[Position] = set()
        self.best_path: List[Position] = []
        self.nodes_explored = 0
        self.backtracks = 0
        self._deadline = 0.0

    def should_search_known_impossible(self) -> bool:
    
        return self.n <= 4


    def _search(self) -> SearchOutcome:
    
    
        needed_depth = self.n * self.n + 200
        if sys.getrecursionlimit() < needed_depth:
            sys.setrecursionlimit(needed_depth)

        self.path = [self.start]
        self.visited = {self.start}
        self.best_path = [self.start]
        self.nodes_explored = 0
        self.backtracks = 0
        self._deadline = time.perf_counter() + self.time_limit

        stopped_reason: Optional[str] = None
        try:
            found = self._backtrack(self.start)
        except SearchBudgetExceeded as budget:
            found = False
            stopped_reason = str(budget)

        stats = {"nodes_explored": self.nodes_explored,
                 "backtracks": self.backtracks,
                 "warnsdorff": self.use_warnsdorff}
        if found:
            return SearchOutcome(
                solution=list(self.path), best_path=list(self.path),
                message=(f"Complete tour found after exploring "
                         f"{self.nodes_explored:,} nodes with "
                         f"{self.backtracks:,} backtracks."),
                stats=stats)
        if stopped_reason:
            message = (f"Search stopped: {stopped_reason}. Best partial path "
                       f"covers {len(self.best_path)} of {self.n ** 2} "
                       f"squares.")
        else:
            message = (f"Exhaustive search finished: no tour exists from "
                       f"{self.start} ({self.nodes_explored:,} nodes "
                       f"explored).")
        stats["stopped_reason"] = stopped_reason
        return SearchOutcome(solution=None, best_path=list(self.best_path),
                             message=message, stats=stats)

    def _backtrack(self, position: Position) -> bool:

        self.nodes_explored += 1
        self._check_budget()

        if len(self.path) == self.n * self.n:
            return True

        for next_position in self._ordered_moves(position):
        
            self.visited.add(next_position)
            self.path.append(next_position)
            if len(self.path) > len(self.best_path):
                self.best_path = list(self.path)

            if self._backtrack(next_position):
                return True

            self.path.pop()
            self.visited.remove(next_position)
            self.backtracks += 1
        return False

    def _ordered_moves(self, position: Position) -> List[Position]:
    
        row, col = position
        moves = get_valid_moves(row, col, self.n, self.visited)
        if not self.use_warnsdorff:
            return moves
        center = (self.n - 1) / 2.0

        def warnsdorff_key(move: Position):
  
            degree = count_onward_moves(move[0], move[1], self.n,
                                        self.visited | {move})
            distance = (move[0] - center) ** 2 + (move[1] - center) ** 2
            return degree, -distance

        return sorted(moves, key=warnsdorff_key)

    def _check_budget(self) -> None:
    
        if self.nodes_explored % 2048 == 0:
            if self.is_cancelled():
                raise SearchBudgetExceeded("cancelled by user")
            if time.perf_counter() > self._deadline:
                raise SearchBudgetExceeded(
                    f"time limit of {self.time_limit:g} s reached")
            self._report_progress(nodes=self.nodes_explored,
                                  depth=len(self.path),
                                  best_depth=len(self.best_path))
        if self.nodes_explored > self.max_nodes:
            raise SearchBudgetExceeded(
                f"node limit of {self.max_nodes:,} reached")
