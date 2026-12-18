from typing import Any, Optional, Sequence, Tuple

from utils.knight_moves import Position, is_inside_board, is_knight_move

# Board limits. The lower limit is the mathematical minimum; the upper limit
# keeps the GUI readable and the evolutionary algorithms tractable.
MIN_BOARD_SIZE = 1
MAX_BOARD_SIZE = 30


class ValidationError(ValueError):
    """Raised when user input or algorithm parameters are invalid."""


def parse_int(value: Any, field_name: str) -> int:
    """
    Convert user input (often a string from an Entry widget) to ``int``.

    Raises:
        ValidationError: if the value is empty, a float, or not numeric.
    """
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a whole number.")
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        raise ValidationError(f"{field_name} is required.")
    try:
        return int(text)
    except ValueError:
        raise ValidationError(
            f"{field_name} must be a whole number (got '{text}')."
        ) from None


def parse_float(value: Any, field_name: str) -> float:
    """Convert user input to ``float`` or raise :class:`ValidationError`."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a number.")
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        raise ValidationError(f"{field_name} is required.")
    try:
        return float(text)
    except ValueError:
        raise ValidationError(
            f"{field_name} must be a number (got '{text}')."
        ) from None


def validate_board_size(value: Any) -> int:
    """Validate and return the board size N."""
    n = parse_int(value, "Board size")
    if not MIN_BOARD_SIZE <= n <= MAX_BOARD_SIZE:
        raise ValidationError(
            f"Board size must be between {MIN_BOARD_SIZE} and "
            f"{MAX_BOARD_SIZE} (got {n})."
        )
    return n


def validate_start_position(row: Any, col: Any, n: int) -> Position:
    """Validate the starting square (zero-based) for an ``n x n`` board."""
    start_row = parse_int(row, "Starting row")
    start_col = parse_int(col, "Starting column")
    if not is_inside_board(start_row, start_col, n):
        raise ValidationError(
            f"Starting position ({start_row}, {start_col}) is outside the "
            f"board. Rows and columns must be between 0 and {n - 1}."
        )
    return start_row, start_col


def validate_positive_int(value: Any, field_name: str,
                          minimum: int = 1,
                          maximum: Optional[int] = None) -> int:
    """Validate an integer parameter within ``[minimum, maximum]``."""
    number = parse_int(value, field_name)
    if number < minimum:
        raise ValidationError(f"{field_name} must be at least {minimum}.")
    if maximum is not None and number > maximum:
        raise ValidationError(f"{field_name} must be at most {maximum}.")
    return number


def validate_probability(value: Any, field_name: str) -> float:
    """Validate a rate/probability parameter in the closed range [0, 1]."""
    number = parse_float(value, field_name)
    if not 0.0 <= number <= 1.0:
        raise ValidationError(f"{field_name} must be between 0 and 1.")
    return number


def validate_positive_float(value: Any, field_name: str) -> float:
    """Validate a strictly positive float (e.g. a time limit in seconds)."""
    number = parse_float(value, field_name)
    if number <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return number


def validate_ga_parameters(population_size: Any, mutation_rate: Any,
                           max_generations: Any,
                           crossover_rate: Any = 0.9,
                           elite_size: Any = 2) -> dict:
    """
    Validate the parameters shared by the Genetic and Memetic algorithms.

    Returns:
        Dictionary of cleaned, correctly typed parameters.
    """
    params = {
        "population_size": validate_positive_int(
            population_size, "Population size", minimum=4, maximum=5000),
        "mutation_rate": validate_probability(mutation_rate, "Mutation rate"),
        "max_generations": validate_positive_int(
            max_generations, "Max generations", minimum=1, maximum=1_000_000),
        "crossover_rate": validate_probability(crossover_rate,
                                               "Crossover rate"),
        "elite_size": validate_positive_int(elite_size, "Elite size",
                                            minimum=0),
    }
    if params["elite_size"] >= params["population_size"]:
        raise ValidationError("Elite size must be smaller than the "
                              "population size.")
    return params


def validate_solution(solution: Optional[Sequence[Position]], n: int,
                      start: Optional[Position] = None) -> Tuple[bool, str]:
    """
    The shared Knight's Tour validator.

    Checks, in order:
      1. The solution contains exactly N^2 positions.
      2. Every position is on the board and appears exactly once.
      3. Every consecutive pair is a legal knight move.
      4. The first position equals the requested starting square.

    Returns:
        ``(True, "Valid ...")`` or ``(False, reason)``.
    """
    if not solution:
        return False, "Solution is empty."
    expected = n * n
    if len(solution) != expected:
        return False, (f"Solution has {len(solution)} positions; "
                       f"expected {expected}.")
    seen = set()
    for index, position in enumerate(solution):
        if (not isinstance(position, (tuple, list)) or len(position) != 2):
            return False, f"Entry {index} is not a (row, col) pair."
        row, col = position
        if not is_inside_board(row, col, n):
            return False, f"Position {tuple(position)} is off the board."
        key = (row, col)
        if key in seen:
            return False, f"Square {key} is visited more than once."
        seen.add(key)
    for step, (a, b) in enumerate(zip(solution, solution[1:]), start=1):
        if not is_knight_move(tuple(a), tuple(b)):
            return False, (f"Move {step}: {tuple(a)} -> {tuple(b)} is not a "
                           f"legal knight move.")
    if start is not None and tuple(solution[0]) != tuple(start):
        return False, (f"Tour starts at {tuple(solution[0])}, not at the "
                       f"requested square {tuple(start)}.")
    return True, "Valid knight's tour."


def known_impossibility(n: int, start: Position) -> Optional[str]:
    """
    Return a reason if it is mathematically known that no open tour exists
    from ``start`` on an ``n x n`` board, otherwise ``None``.

    * N = 2, 3, 4: no open knight's tour exists at all.
    * Odd N >= 5: a knight alternates square colours on every move. With an
      odd number of squares, one colour has one extra square, so the tour
      must start (and end) on the majority colour, i.e. squares where
      ``(row + col)`` is even.
    """
    if n in (2, 3, 4):
        return f"No open knight's tour exists on a {n}x{n} board."
    if n % 2 == 1 and n >= 5 and (start[0] + start[1]) % 2 == 1:
        return (f"No tour exists from {start} on a {n}x{n} board: with an "
                f"odd number of squares the tour must start on a square "
                f"where row + col is even (colour parity argument).")
    return None
