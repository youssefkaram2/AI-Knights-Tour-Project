from typing import Iterable, List, Optional, Sequence, Set, Tuple

Position = Tuple[int, int]


KNIGHT_MOVES: Tuple[Position, ...] = (
    (2, 1), (1, 2), (-1, 2), (-2, 1),
    (-2, -1), (-1, -2), (1, -2), (2, -1),
)


def is_inside_board(row: int, col: int, n: int) -> bool:
   
    return 0 <= row < n and 0 <= col < n


def is_knight_move(start: Position, end: Position) -> bool:

    d_row = abs(start[0] - end[0])
    d_col = abs(start[1] - end[1])
    return (d_row, d_col) in ((1, 2), (2, 1))


def get_valid_moves(row: int, col: int, n: int,
                    visited: Optional[Set[Position]] = None) -> List[Position]:

    moves = []
    for d_row, d_col in KNIGHT_MOVES:
        new_row, new_col = row + d_row, col + d_col
        if not is_inside_board(new_row, new_col, n):
            continue
        if visited is not None and (new_row, new_col) in visited:
            continue
        moves.append((new_row, new_col))
    return moves


def count_onward_moves(row: int, col: int, n: int,
                       visited: Set[Position]) -> int:

    return len(get_valid_moves(row, col, n, visited))


def position_to_index(position: Position, n: int) -> int:

    return position[0] * n + position[1]


def index_to_position(index: int, n: int) -> Position:

    return divmod(index, n)


def build_adjacency(n: int) -> List[List[int]]:

    adjacency = []
    for index in range(n * n):
        row, col = index_to_position(index, n)
        adjacency.append([position_to_index(p, n)
                          for p in get_valid_moves(row, col, n)])
    return adjacency


def count_legal_transitions(path: Sequence[Position]) -> int:
    return sum(1 for a, b in zip(path, path[1:]) if is_knight_move(a, b))


def longest_legal_prefix(path: Sequence[Position]) -> int:

    if not path:
        return 0
    seen = {path[0]}
    length = 1
    for previous, current in zip(path, path[1:]):
        if current in seen or not is_knight_move(previous, current):
            break
        seen.add(current)
        length += 1
    return length


def as_positions(items: Iterable[Sequence[int]]) -> List[Position]:
    
    return [(int(item[0]), int(item[1])) for item in items]
