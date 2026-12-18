import argparse
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from algorithms import ALGORITHMS, create_solver  
from algorithms.genetic import GeneticAlgorithmSolver  
from utils.performance import format_seconds  
from utils.validation import (ValidationError, validate_board_size, 
                              validate_start_position)

CLI_NAMES = {
    "backtracking": "Backtracking",
    "ga": "Genetic Algorithm",
    "genetic": "Genetic Algorithm",
    "ma": "Memetic Algorithm",
    "memetic": "Memetic Algorithm",
}


def run_gui() -> int:
    try:
        import tkinter as tk
    except ImportError:
        print("Tkinter is not installed for this Python interpreter.\n"
              "  Windows/macOS: reinstall Python from python.org and keep "
              "'tcl/tk' selected.\n"
              "  Ubuntu/Debian: sudo apt install python3-tk\n"
              "You can still use the command-line mode: python main.py --cli",
              file=sys.stderr)
        return 1
    from interface import KnightTourApp

    root = tk.Tk()
    KnightTourApp(root)
    root.mainloop()
    return 0


def format_board(path, n: int) -> str:
    order = {square: step for step, square in enumerate(path, start=1)}
    width = len(str(n * n)) + 1
    lines = []
    for row in range(n):
        cells = [str(order.get((row, col), ".")).rjust(width)
                 for col in range(n)]
        lines.append("".join(cells))
    return "\n".join(lines)


def print_result(result) -> None:
    n = result.board_size
    print(f"\n=== {result.algorithm} | {n}x{n} | start {result.start} ===")
    print(f"Valid solution : {'YES' if result.success else 'NO'}")
    print(f"Execution time : {format_seconds(result.execution_time)}")
    print(f"Visited squares: {result.visited_squares}/{n * n}")
    if result.fitness is not None:
        print(f"Fitness        : {result.fitness}/{result.max_fitness}")
        print(f"Generations    : {result.generations}")
    print(f"Message        : {result.message}")
    path = result.solution if result.success else result.best_path
    if path and n <= 20:
        label = "Tour" if result.success else "Best partial legal path"
        print(f"{label}:\n{format_board(path, n)}")


def run_cli(args: argparse.Namespace) -> int:
    
    try:
        n = validate_board_size(args.size)
        start = validate_start_position(args.row, args.col, n)
    except ValidationError as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    names = list(ALGORITHMS) if args.compare else [CLI_NAMES[args.algorithm]]
    results = []
    for name in names:
        options = {}
        if name == "Backtracking":
            options = {"use_warnsdorff": not args.no_warnsdorff,
                       "time_limit": args.time_limit}
        else:
            options = {"population_size": args.population,
                       "mutation_rate": args.mutation_rate,
                       "max_generations": args.generations,
                       "time_limit": args.time_limit,
                       "seed": args.seed,
                       "selection": args.selection,
                       "crossover": args.crossover,
                       "mutation": args.mutation,
                       "survivor": args.survivor,
                       "elite_size": args.elite_size}
        try:
            solver = create_solver(name, n, start, **options)
        except (ValidationError, ValueError) as error:
            print(f"Parameter error: {error}", file=sys.stderr)
            return 2
        result = solver.solve()
        results.append(result)
        print_result(result)

    if args.compare:
        print("\n" + "-" * 78)
        print(f"{'Algorithm':28}{'Valid':>7}{'Time':>12}{'Visited':>10}"
              f"{'Fitness':>11}{'Gens':>8}")
        for r in results:
            fitness = ("n/a" if r.fitness is None
                       else f"{r.fitness}/{r.max_fitness}")
            gens = "n/a" if r.generations is None else str(r.generations)
            print(f"{r.algorithm:28}{('yes' if r.success else 'no'):>7}"
                  f"{format_seconds(r.execution_time):>12}"
                  f"{r.visited_squares:>6}/{n * n:<3}{fitness:>11}{gens:>8}")
        print("Note: GA and MA are stochastic; results vary between runs "
              "unless --seed is given.")
    return 0 if all(r.success for r in results) else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Knight's Tour Problem "
                                                 "Solver")
    parser.add_argument("--cli", action="store_true",
                        help="run in the terminal instead of the GUI")
    parser.add_argument("-n", "--size", default="8", help="board size N")
    parser.add_argument("-r", "--row", default="0", help="start row (0-based)")
    parser.add_argument("-c", "--col", default="0",
                        help="start column (0-based)")
    parser.add_argument("-a", "--algorithm", default="backtracking",
                        choices=sorted(CLI_NAMES))
    parser.add_argument("--compare", action="store_true",
                        help="run all three algorithms")
    parser.add_argument("--no-warnsdorff", action="store_true",
                        help="plain backtracking without the heuristic")
    parser.add_argument("--population", type=int, default=100)
    parser.add_argument("--mutation-rate", type=float, default=0.2)
    parser.add_argument("--generations", type=int, default=500)
    parser.add_argument("--selection", default="tournament",
                        choices=GeneticAlgorithmSolver.SELECTIONS,
                        help="GA/MA parent selection")
    parser.add_argument("--crossover", default="ox",
                        choices=GeneticAlgorithmSolver.CROSSOVERS)
    parser.add_argument("--mutation", default="mixed",
                        choices=GeneticAlgorithmSolver.MUTATIONS)
    parser.add_argument("--survivor", default="generational",
                        choices=GeneticAlgorithmSolver.SURVIVORS)
    parser.add_argument("--elite-size", type=int, default=2)
    parser.add_argument("--time-limit", type=float, default=30.0)
    parser.add_argument("--seed", type=int, default=None)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.cli or args.compare:
        return run_cli(args)
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
