# Knight's Tour Solver (AI310 / CS361 - Fall 2026)

Solves the Knight's Tour on a user-selected N×N board using three algorithms:
- Backtracking (with optional Warnsdorff move ordering)
- Genetic Algorithm (GA)
- Memetic Algorithm (MA: GA + 2-opt hill-climbing local search)

The project has a Tkinter GUI with board visualisation and tour animation.

## Requirements
- Python 3.10+ (developed on 3.13)
- matplotlib (used only by experiments.py)

## How to run
pip install -r requirements.txt
python main.py # launch the GUI
python experiments.py # run experiments, save CSVs and plots in results/

text


## Project structure
algorithms/ base solver, backtracking, genetic, memetic
utils/ knight moves, tour validation, performance helpers
visualization/ board drawing and animation
results/ experiment CSVs and plots used in the report
docs/Report.pdf final project report
main.py entry point
interface.py Tkinter GUI
experiments.py experiments and plots

text


## Team
| ID | Name |
|---|---|
| 212130287 | حلمي ناصر حلمي |
| 212400666 | عمرو عادل يونس سيد |
| 212400882 | يوسف نشأت سليمان |
| 212401006 | عمرو محمد عاشور |
| 212401404 | يوسف كرم سمير |
| 212401659 | يوسف مرقس عيسى |
