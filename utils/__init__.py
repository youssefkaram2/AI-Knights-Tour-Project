"""Shared utilities: knight moves, validation and performance helpers."""

from utils.knight_moves import (KNIGHT_MOVES, get_valid_moves,
                                is_inside_board, is_knight_move)
from utils.validation import (ValidationError, known_impossibility,
                              validate_board_size, validate_solution,
                              validate_start_position)
from utils.performance import Timer, count_visited_squares

__all__ = [
    "KNIGHT_MOVES", "get_valid_moves", "is_inside_board", "is_knight_move",
    "ValidationError", "known_impossibility", "validate_board_size",
    "validate_solution", "validate_start_position",
    "Timer", "count_visited_squares",
]
