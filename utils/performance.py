import time
from typing import Dict, List, Optional, Sequence

from utils.knight_moves import Position, longest_legal_prefix
from utils.validation import validate_solution


class Timer:


    def __init__(self) -> None:
        self._start: Optional[float] = None
        self.elapsed: float = 0.0

    def __enter__(self) -> "Timer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *exc_info) -> None:
        self.elapsed = time.perf_counter() - self._start

    def current(self) -> float:

        if self._start is None:
            return 0.0
        return time.perf_counter() - self._start


def count_visited_squares(path: Optional[Sequence[Position]]) -> int:

    if not path:
        return 0
    return longest_legal_prefix(list(path))


def is_valid_solution(path: Optional[Sequence[Position]], n: int,
                      start: Optional[Position] = None) -> bool:
    return validate_solution(path, n, start)[0]


def coverage_percentage(visited: int, n: int) -> float:

    total = n * n
    return 100.0 * visited / total if total else 0.0


def collect_statistics(results: List[Dict]) -> List[Dict]:

    rows = []
    for result in results:
        n = result.get("board_size", 0)
        rows.append({
            "algorithm": result.get("algorithm", "?"),
            "success": bool(result.get("success")),
            "execution_time": float(result.get("execution_time", 0.0)),
            "visited_squares": int(result.get("visited_squares", 0)),
            "total_squares": n * n,
            "coverage": coverage_percentage(
                int(result.get("visited_squares", 0)), n),
            "fitness": result.get("fitness"),
            "max_fitness": result.get("max_fitness"),
            "generations": result.get("generations"),
            "message": result.get("message", ""),
        })
    return rows


def format_seconds(seconds: float) -> str:

    if seconds < 1e-3:
        return f"{seconds * 1e6:.0f} µs"
    if seconds < 1:
        return f"{seconds * 1e3:.2f} ms"
    return f"{seconds:.3f} s"
