"""Knight's Tour algorithms and a factory used by the GUI and CLI."""

from algorithms.base import KnightTourSolver, SolverResult
from algorithms.backtracking import BacktrackingSolver
from algorithms.genetic import GeneticAlgorithmSolver
from algorithms.memetic import MemeticAlgorithmSolver

ALGORITHMS = {
    "Backtracking": BacktrackingSolver,
    "Genetic Algorithm": GeneticAlgorithmSolver,
    "Memetic Algorithm": MemeticAlgorithmSolver,
}


def create_solver(algorithm_name: str, n: int, start, **options):
    """
    Build a solver by its display name.

    Args:
        algorithm_name: One of the keys of ``ALGORITHMS``.
        n: Board size.
        start: Starting square ``(row, col)``.
        **options: Algorithm-specific keyword arguments.
    """
    try:
        solver_class = ALGORITHMS[algorithm_name]
    except KeyError:
        raise ValueError(f"Unknown algorithm '{algorithm_name}'. "
                         f"Choose from {list(ALGORITHMS)}.") from None
    return solver_class(n, start, **options)


__all__ = ["KnightTourSolver", "SolverResult", "BacktrackingSolver",
           "GeneticAlgorithmSolver", "MemeticAlgorithmSolver", "ALGORITHMS",
           "create_solver"]
