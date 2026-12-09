# Suppressing Varroa invasion and protecting a seasonal honeybee colony

Coursework for DESE71019 Modelling and Simulation (Imperial College London, 2026/27) by Carsten Zhang and Boxuan Ye.

When should a beekeeper treat a hive against *Varroa destructor*, and does the rule that stops mites spreading also save the colony? The project builds a six-stage model, from adult bees alone to a seasonally forced bee–mite system with instantaneous treatments, and compares calendar, monitoring and learned treatment strategies.

## Contents

| Path | What it is |
|---|---|
| [simulation/report/submission.pdf](simulation/report/submission.pdf) | The report |
| [simulation/report/submission.typ](simulation/report/submission.typ) | Report source (Typst) |
| [simulation/honeybee_varroa.ipynb](simulation/honeybee_varroa.ipynb) | Executable notebook with the model, analyses, interactive explorers and checks |
| [simulation/outputs/figures/policy_comparison.gif](simulation/outputs/figures/policy_comparison.gif) | Animation comparing the treatment strategies |
| [simulation/outputs](simulation/outputs) | Figures and cached results of the heavy experiments |
| [simulation/tests](simulation/tests) | Tests that run the notebook and check the numbers quoted in the report |
| [project-page](project-page) | Interactive web page: pick treatment dates and see how the colony fares. [Open it live](https://ybx420.github.io/Modelling-and-simulation-Honeybee-Colony/project-page/) |

The notebook is large, so GitHub may not preview it. Download it, or open it through [nbviewer](https://nbviewer.org/github/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/simulation/honeybee_varroa.ipynb).

## Run it

Install the dependencies in a virtual environment. The results were produced with Python 3.12, and the tests also pass on Python 3.13.

```powershell
cd simulation
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip install jupyterlab
.\.venv\Scripts\jupyter-lab honeybee_varroa.ipynb
```

Choose `RUN_HEAVY` in the first cell and run all cells.

| Mode | What it does | Time |
|---|---|---|
| `cached` (default) | Loads the saved results in `outputs/cache` and runs the live model sections and checks | About 50 seconds |
| `small` | Recomputes reduced grids for a quick check | About 8 minutes with 3 workers |
| `full` | Regenerates every saved result | Hours, depending on `N_WORKERS` |

Run the tests from `simulation/`. They execute the notebook in a fresh kernel and check the numbers quoted in the report.

```powershell
.\.venv\Scripts\python -m pytest tests -q
```

`python sensitivity_round1.py --workers 4` reruns the sensitivity screen, and `python report/refresh_report_figures.py` rebuilds the report's figure panels from the saved plots. Compile the report from `simulation/` with `typst compile --root . report/submission.typ`.
