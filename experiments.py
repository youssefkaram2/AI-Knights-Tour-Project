import argparse
import csv
import os
import statistics
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

try:
    import matplotlib
    matplotlib.use("Agg")  
    import matplotlib.pyplot as plt
except ImportError:  
    print("matplotlib is required for the plots:  pip install matplotlib",
          file=sys.stderr)
    raise SystemExit(1)

from algorithms import GeneticAlgorithmSolver, MemeticAlgorithmSolver  

ALGORITHMS = {"GA": GeneticAlgorithmSolver, "MA": MemeticAlgorithmSolver}
COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b"]

Config = Tuple[str, Dict[str, Any]]



def run_once(algorithm: str, n: int, seed: int,
             options: Dict[str, Any]) -> Dict[str, Any]:
    solver = ALGORITHMS[algorithm](n, (0, 0), seed=seed, **options)
    result = solver.solve()
    stats = result.stats
    return {
        "success": result.success,
        "fitness": result.fitness or 0,
        "max_fitness": result.max_fitness or (n * n - 1),
        "generations": result.generations or 0,
        "time": result.execution_time,
        "history": stats.get("history", []),
        "gen_best_history": stats.get("gen_best_history", []),
        "avg_history": stats.get("avg_history", []),
    }


def run_config(algorithm: str, n: int, runs: int, base_seed: int,
               options: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Repeat one configuration with seeds base_seed, base_seed + 1, ..."""
    return [run_once(algorithm, n, base_seed + i, options)
            for i in range(runs)]


def pad(history: Sequence[float], length: int) -> List[float]:

    history = list(history)
    return history + [history[-1]] * (length - len(history))


def mean_curve(runs: List[Dict[str, Any]], key: str,
               normalise: bool = True):
    length = max(len(r[key]) for r in runs)
    columns = []
    for r in runs:
        scale = r["max_fitness"] if normalise and r["max_fitness"] else 1
        columns.append([v / scale for v in pad(r[key], length)])
    mean = [statistics.fmean(col) for col in zip(*columns)]
    low = [min(col) for col in zip(*columns)]
    high = [max(col) for col in zip(*columns)]
    return mean, low, high


def summarise(runs: List[Dict[str, Any]]) -> Dict[str, float]:
    """Averages used in the tables and bar charts."""
    ratios = [r["fitness"] / r["max_fitness"] for r in runs]
    return {
        "success_rate": 100.0 * sum(r["success"] for r in runs) / len(runs),
        "fitness_pct": 100.0 * statistics.fmean(ratios),
        "fitness_std": 100.0 * (statistics.pstdev(ratios)
                                if len(ratios) > 1 else 0.0),
        "generations": statistics.fmean(r["generations"] for r in runs),
        "time": statistics.fmean(r["time"] for r in runs),
    }


def save(fig, out_dir: str, name: str) -> None:
    fig.tight_layout()
    path = os.path.join(out_dir, name)
    fig.savefig(path, dpi=140)
    plt.close(fig)
    print(f"  saved {path}")


def plot_convergence(runs, title: str, out_dir: str, name: str) -> None:
    
    fig, ax = plt.subplots(figsize=(8, 5))
    series = [("gen_best_history", "Best of the generation", COLORS[2], "-"),
              ("history", "Best so far", COLORS[0], "--"),
              ("avg_history", "Population average", COLORS[3], "-")]
    for key, label, color, style in series:
        mean, low, high = mean_curve(runs, key)
        x = list(range(len(mean)))
        ax.plot(x, [100 * v for v in mean], label=label, color=color,
                linewidth=2, linestyle=style)
        ax.fill_between(x, [100 * v for v in low], [100 * v for v in high],
                        color=color, alpha=0.12)
    ax.axhline(100, color="grey", linestyle="--", linewidth=1,
               label="Complete tour (100 %)")
    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness (% of maximum N² − 1)")
    ax.set_title(title)
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    save(fig, out_dir, name)


def plot_compare(ga_runs, ma_runs, title: str, out_dir: str) -> None:
    
    fig, ax = plt.subplots(figsize=(8, 5))
    for runs, label, color in ((ga_runs, "Genetic Algorithm", COLORS[0]),
                               (ma_runs, "Memetic Algorithm", COLORS[1])):
        mean, low, high = mean_curve(runs, "history")
        x = list(range(len(mean)))
        ax.plot(x, [100 * v for v in mean], label=label, color=color,
                linewidth=2)
        ax.fill_between(x, [100 * v for v in low], [100 * v for v in high],
                        color=color, alpha=0.15)
    ax.set_xscale("symlog", linthresh=5)
    ax.set_xlabel("Generation (symmetric log scale)")
    ax.set_ylabel("Best fitness (% of maximum)")
    ax.set_title(title)
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    save(fig, out_dir, "convergence_compare.png")


def plot_factor(factor: str, algorithm: str, n: int,
                results: List[Tuple[str, List[Dict[str, Any]]]],
                curve_key: str, out_dir: str, note: str = "") -> None:
    
    labels = [label for label, _ in results]
    stats = [summarise(runs) for _, runs in results]
    colors = [COLORS[i % len(COLORS)] for i in range(len(labels))]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    ax = axes[0][0]
    for (label, runs), color in zip(results, colors):
        mean, _, _ = mean_curve(runs, curve_key)
        ax.plot(range(len(mean)), [100 * v for v in mean], label=label,
                color=color, linewidth=2)
    curve_title = ("Best fitness of each generation"
                   if curve_key == "gen_best_history"
                   else "Best fitness so far")
    ax.set_title(curve_title)
    ax.set_xlabel("Generation")
    ax.set_ylabel("% of maximum fitness")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    x = range(len(labels))
    ax = axes[0][1]
    ax.bar(x, [s["fitness_pct"] for s in stats],
           yerr=[s["fitness_std"] for s in stats], color=colors, capsize=4)
    ax.set_title("Final best fitness (mean ± std)")
    ax.set_ylabel("% of maximum fitness")
    low = min(s["fitness_pct"] - s["fitness_std"] for s in stats)
    ax.set_ylim(max(0, min(low, 100) - 5), 101)

    ax = axes[1][0]
    bars = ax.bar(x, [s["success_rate"] for s in stats], color=colors)
    for bar, s in zip(bars, stats):
        ax.text(bar.get_x() + bar.get_width() / 2, s["success_rate"] + 1.5,
                f"{s['success_rate']:.0f} %", ha="center", fontsize=9)
    ax.set_title("Success rate (complete tour found)")
    ax.set_ylabel("% of runs")
    ax.set_ylim(0, 105)

    ax = axes[1][1]
    ax.bar(x, [s["time"] for s in stats], color=colors)
    ax.set_title("Mean execution time")
    ax.set_ylabel("seconds")

    for ax in (axes[0][1], axes[1][0], axes[1][1]):
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=9)
        ax.grid(axis="y", alpha=0.3)
    runs_per = len(results[0][1])
    fig.suptitle(f"{algorithm}: effect of {factor}  "
                 f"(N={n}, {runs_per} runs per setting{note})",
                 fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    slug = algorithm.lower().replace(" vs ", "_vs_").replace(" ", "_")
    path = os.path.join(out_dir, f"{factor}_{slug}.png")
    fig.savefig(path, dpi=140)
    plt.close(fig)
    print(f"  saved {path}")


def print_table(title: str, results) -> None:
    print(f"\n{title}")
    print(f"  {'setting':26}{'success %':>10}{'fitness %':>11}"
          f"{'gens':>8}{'time (s)':>10}")
    for label, runs in results:
        s = summarise(runs)
        print(f"  {label:26}{s['success_rate']:>10.0f}"
              f"{s['fitness_pct']:>11.1f}{s['generations']:>8.1f}"
              f"{s['time']:>10.3f}")


def write_csvs(out_dir: str, all_rows: List[Dict[str, Any]],
               summary_rows: List[Dict[str, Any]]) -> None:
    for name, rows in (("all_runs.csv", all_rows),
                       ("summary.csv", summary_rows)):
        if not rows:
            continue
        path = os.path.join(out_dir, name)
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"  saved {path}")


def sweeps(base: Dict[str, Any]) -> Dict[str, Tuple[List[Config], str]]:
    """Factor name -> (configurations, curve key to plot)."""
    def with_(**changes: Any) -> Dict[str, Any]:
        return dict(base, **changes)

    return {
        "selection": ([(name, with_(selection=name)) for name in
                       GeneticAlgorithmSolver.SELECTIONS], "history"),
        "crossover": ([("OX (order)", with_(crossover="ox")),
                       ("PMX (partially mapped)", with_(crossover="pmx"))],
                      "history"),
        "mutation": ([(name, with_(mutation=name)) for name in
                      GeneticAlgorithmSolver.MUTATIONS], "history"),
        "survivor": ([("generational + elitism", with_(
            survivor="generational")),
            ("mu + lambda", with_(survivor="mu_plus_lambda"))], "history"),
        "elitism": ([(f"elite size {e}", with_(elite_size=e))
                     for e in (0, 1, 2, 5)], "gen_best_history"),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.
                                     RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=10,
                        help="runs per setting (default 10)")
    parser.add_argument("--quick", action="store_true",
                        help="smaller budget for a fast try-out")
    parser.add_argument("--seed", type=int, default=100,
                        help="first random seed (default 100)")
    parser.add_argument("--out", default=os.path.join(PROJECT_ROOT,
                                                      "results"),
                        help="output folder (default: results/)")
    parser.add_argument("--only", nargs="+", metavar="NAME", help=(
        "run only some experiments: convergence selection crossover "
        "mutation population survivor elitism local_search"))
    args = parser.parse_args(argv)

    runs = 4 if args.quick and args.runs == 10 else args.runs

    ga_n, ma_n = (6, 12) if args.quick else (6, 14)
    ga_budget = {"population_size": 50,
                 "max_generations": 100 if args.quick else 200,
                 "time_limit": 30.0}
    ma_budget = {"population_size": 20,
                 "max_generations": 40 if args.quick else 80,
                 "time_limit": 60.0}
    wanted = set(args.only) if args.only else {
        "convergence", "selection", "crossover", "mutation", "population",
        "survivor", "elitism", "local_search"}
    os.makedirs(args.out, exist_ok=True)

    all_rows: List[Dict[str, Any]] = []
    summary_rows: List[Dict[str, Any]] = []

    def record(experiment: str, algorithm: str, n: int, results) -> None:
        for label, run_list in results:
            for index, run in enumerate(run_list):
                all_rows.append({
                    "experiment": experiment, "algorithm": algorithm,
                    "n": n, "setting": label, "run": index,
                    "success": run["success"], "fitness": run["fitness"],
                    "max_fitness": run["max_fitness"],
                    "generations": run["generations"],
                    "time_s": round(run["time"], 6)})
            s = summarise(run_list)
            summary_rows.append({
                "experiment": experiment, "algorithm": algorithm, "n": n,
                "setting": label, "runs": len(run_list),
                "success_rate_pct": round(s["success_rate"], 1),
                "mean_fitness_pct": round(s["fitness_pct"], 2),
                "std_fitness_pct": round(s["fitness_std"], 2),
                "mean_generations": round(s["generations"], 2),
                "mean_time_s": round(s["time"], 4)})

    started = time.perf_counter()

    if "convergence" in wanted:
        print("\n[convergence] fitness across generations")
        conv_ga_n = 8
        ga_conv = run_config("GA", conv_ga_n, runs, args.seed, dict(
            population_size=100, max_generations=150 if args.quick else 400,
            time_limit=60.0))
        ma_conv = run_config("MA", ma_n, runs, args.seed, dict(
            ma_budget, population_size=50))
        plot_convergence(ga_conv, f"Genetic Algorithm convergence "
                                  f"(N={conv_ga_n}, population 100, "
                                  f"{runs} runs)", args.out,
                         "convergence_ga.png")
        plot_convergence(ma_conv, f"Memetic Algorithm convergence "
                                  f"(N={ma_n}, population 50, "
                                  f"{runs} runs)", args.out,
                         "convergence_ma.png")
        ma_same = run_config("MA", conv_ga_n, runs, args.seed, dict(
            population_size=100, max_generations=150 if args.quick else 400,
            time_limit=60.0))
        plot_compare(ga_conv, ma_same, f"GA vs MA on the same board "
                                       f"(N={conv_ga_n}, population 100)",
                     args.out)
        record("convergence", "GA", conv_ga_n, [("population 100", ga_conv)])
        record("convergence", "MA", ma_n, [("population 50", ma_conv)])
        record("convergence", "MA", conv_ga_n, [("population 100", ma_same)])
        print_table(f"GA convergence runs (N={conv_ga_n})",
                    [("population 100", ga_conv)])
        print_table(f"MA convergence runs (N={ma_n})",
                    [("population 50", ma_conv)])

    for algorithm, n, budget in (("GA", ga_n, ga_budget),
                                 ("MA", ma_n, ma_budget)):
        factor_sets = sweeps(budget)
        for factor, (configs, curve_key) in factor_sets.items():
            if factor not in wanted:
                continue
            print(f"\n[{factor}] {algorithm}, N={n}")
            results = [(label, run_config(algorithm, n, runs, args.seed,
                                          options))
                       for label, options in configs]
            print_table(f"{algorithm}: {factor} (N={n})", results)
            plot_factor(factor, algorithm, n, results, curve_key, args.out)
            record(factor, algorithm, n, results)

        if "population" in wanted:
            print(f"\n[population] {algorithm}, N={n}")
            sizes = (10, 25, 50, 100) if algorithm == "GA" else (5, 10, 20, 50)
            results = [(f"population {size}", run_config(
                algorithm, n, runs, args.seed,
                dict(budget, population_size=size, elite_size=min(2, size - 1)
                     )))
                for size in sizes]
            print_table(f"{algorithm}: population size (N={n})", results)
            plot_factor("population", algorithm, n, results, "history",
                        args.out, note=", same generation budget")
            record("population", algorithm, n, results)

    if "local_search" in wanted:
        ls_n = 8
        base = {"population_size": 30,
                "max_generations": 60 if args.quick else 100,
                "time_limit": 30.0}
        print(f"\n[local_search] N={ls_n}")
        configs: List[Config] = [("GA (no local search)", base)]
        configs += [(f"MA rate {rate}", dict(base, local_search_rate=rate))
                    for rate in (0.1, 0.5, 1.0)]
        configs += [(f"MA steps {steps}", dict(base, local_search_iterations=
                                               steps))
                    for steps in (5, 50)]
        results = []
        for label, options in configs:
            algorithm = "GA" if label.startswith("GA") else "MA"
            results.append((label, run_config(algorithm, ls_n, runs,
                                              args.seed, options)))
        print_table(f"Local search (N={ls_n})", results)
        plot_factor("local_search", "GA vs MA", ls_n, results, "history",
                    args.out)
        record("local_search", "GA/MA", ls_n, results)

    print()
    write_csvs(args.out, all_rows, summary_rows)
    print(f"\nFinished in {time.perf_counter() - started:.1f} s. "
          f"Plots and CSV files are in: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
