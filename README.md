# Suppressing Varroa invasion and protecting a seasonal honeybee colony

Coursework for DESE71019 Modelling and Simulation (Imperial College London, 2026/27) by Carsten Zhang and Boxuan Ye.

When should a beekeeper treat a hive against *Varroa destructor*, and does the rule that stops mites spreading also save the colony? The project builds a six-stage model, from adult bees alone to a seasonally forced bee–mite system with instantaneous treatments, and compares calendar, monitoring and learned treatment strategies.

## Contents

| Path | What it is |
|---|---|
| [simulation/report/submission.pdf](simulation/report/submission.pdf) | The report |
| [simulation/report/submission.typ](simulation/report/submission.typ) | Report source (Typst) |
| [Notebook contents](simulation/honeybee_varroa.ipynb) | Start here to read the seven report chapters, references and seven appendices |
| [Chapter notebooks](simulation/sections/README.md) | Open any chapter independently. Each has its own explanation and results |
| [Shared model](simulation/colony_model.py) | Population equations, treatment rules and integration used by the notebooks and experiments |
| [simulation/outputs/figures/policy_comparison.gif](simulation/outputs/figures/policy_comparison.gif) | Animation comparing the treatment strategies |
| [simulation/outputs](simulation/outputs) | Figures and cached results of the heavy experiments |
| [simulation/tests](simulation/tests) | Tests for individual chapters, the full workflow and numbers quoted in the report |
| [project-page](project-page) | Interactive web page: pick treatment dates and see how the colony fares. [Open it live](https://ybx420.github.io/Modelling-and-simulation-Honeybee-Colony/project-page/) |

For the colony equations, open [Model ladder](simulation/sections/02_model_ladder/model_ladder.ipynb). For the day-125 example and the policy comparison, open [Treatment strategies](simulation/sections/05_treatment_strategies/treatment_strategies.ipynb). The chapter notebooks include saved outputs for reading on GitHub.

## Run it

Install the dependencies in a virtual environment. The results were produced with Python 3.12, and the tests also pass on Python 3.13.

```powershell
cd simulation
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip install jupyterlab
.\.venv\Scripts\jupyter-lab honeybee_varroa.ipynb
```

Choose a chapter from the contents page and use **Run All**. Each chapter can start in a fresh Python kernel. Edit and save its `.ipynb` directly.

## Reproduce the full experiments

From `simulation/`, run `python run_experiments.py` to reproduce the complete sequence of plots and numerical checks. Set the environment variable `BEE_RUN_HEAVY` to choose the sweep size.

| Mode | What it does | Time |
|---|---|---|
| `cached` (default) | Loads the saved results in `outputs/cache` and runs the live model sections and checks | About 2–3 minutes on the verification machine |
| `small` | Recomputes reduced grids for a quick check | About 8 minutes with 3 workers |
| `full` | Regenerates every saved result | Hours, depending on `N_WORKERS` |

Q-learning uses its own `BEE_RUN_EXTENSIONS` switch (`cached`, `small` or `full`). Run the tests from `simulation/` to check the chapter links, execute each computational chapter in a fresh kernel and verify the report numbers.

```powershell
.\.venv\Scripts\python -m pytest tests -q
```

`python sensitivity_round1.py --workers 4` reruns the sensitivity screen, and `python report/refresh_report_figures.py` rebuilds the report's figure panels from the saved plots. Compile the report from `simulation/` with `typst compile --root . report/submission.typ`.
