# Honeybee–Varroa submission

The [report](report/submission.pdf) and [notebook](honeybee_varroa.ipynb) compare local mite invasion with protection of a seasonally forced colony after a finite introduction. The notebook contains the model code, a harm calibration against field targets, four interactive explorations with static figures, paired policy comparisons and numerical checks.

## Report diagrams

Figures 1 and 2 in [submission.typ](report/submission.typ) use independently authored, editable vector artwork: [worker and mite life histories](outputs/figures/life_cycle.svg) and [the four-state model](outputs/figures/system_diagram.svg). Edit these SVGs directly; their labels, illustrations and connectors are vector elements. The notebook's older PNG diagrams are separate assets, so rerunning the notebook does not overwrite the report artwork.

Compile the report from this directory with `typst compile --root . report/submission.typ`. The `--root .` lets the report read the figures in `outputs/`. Check the resulting pages at their printed size after changing a diagram or caption.

Run `python report/refresh_report_figures.py` to rebuild the report panels for Figures 3, 5, 6, 7, 8 and 10 from the saved plots and numerical results. It writes the report-only PNGs without running the notebook.

## Run the notebook

From the repository root, enter the Python submission directory and install the dependencies. The example uses PowerShell and Python 3.12.

~~~powershell
cd simulation
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt -c requirements-tested.txt
~~~

The pins in **requirements-tested.txt** (NumPy 1.26 and others) need Python 3.12; several fail to build on Python 3.13 and later. On those versions install with **requirements.txt** alone (`pip install -r requirements.txt`). The tests pass with the latest releases (checked with Python 3.13, NumPy 2.5 and SciPy 1.18).

Open **honeybee_varroa.ipynb** in a Jupyter frontend with that environment as the Python kernel. For JupyterLab, install and launch it with the same interpreter.

~~~powershell
.\.venv\Scripts\python -m pip install jupyterlab
.\.venv\Scripts\jupyter-lab honeybee_varroa.ipynb
~~~

Choose **RUN_HEAVY** in the first cell and run all cells.

| Mode | Behavior | Expected time |
|---|---|---|
| **cached** (default) | Loads the shipped JSON results and runs the live model sections and checks | About 50 seconds in the fresh Windows test environment |
| **small** | Recomputes reduced grids and draws for a smoke run. Uses short Lyapunov screens | About 7 minutes 31 seconds with 3 workers |
| **full** | Regenerates the shipped caches, including the full basin, factorial and Lyapunov experiments | Depends on hardware and **N_WORKERS**. See each cache's execution record |

The heavy experiments are saved in [outputs/cache](outputs/cache/). These include `calibration.json` (harm calibration) and `finite_fixed.json` (fixed schedules optimised for colony protection, about 30 minutes on 4 workers). Cached mode refuses a cache whose recorded settings differ from the notebook's, and warns when a recorded code fingerprint no longer matches.

Set **N_WORKERS** to 1 for serial execution. Higher settings use joblib's loky backend. The notebook embeds the [GIF](outputs/figures/policy_comparison.gif), and the repository also provides an [MP4](outputs/figures/policy_comparison.mp4). Full mode regenerates the animation and writes the MP4 when ffmpeg is available. Cache files include seeds, settings, package versions and elapsed time.

## Verify

~~~powershell
.\.venv\Scripts\python -m pytest tests -q
~~~

The tests execute the notebook in a fresh kernel with sliders skipped and compare the [saved checks](outputs/checks.json) against the regression anchors. The checks include recomputing representative paired draws from the matched experiment and rerunning them at a tighter solver tolerance. The notebook runs with the pinned NumPy 1.26 and with NumPy 2.x. The day-20 phoretic-only winter pulse has a multiplier of 0.892409. The 0.872 diagnostic applies 99% kill to both mite compartments.

See the [assessment evidence map](docs/ASSESSMENT_EVIDENCE.md) for the results supporting each criterion.

## Parameter uncertainty and first sensitivity screen

Section 1 of the notebook and [the parameter ledger](PARAMETER_PROVENANCE.md) mark unresolved (U), evidence-constrained (R), design (D), normalisation (N) and inactive (I) quantities. Every active range, its endpoint provenance and its first-round coverage are specified in [sensitivity_ranges.json](sensitivity_ranges.json). An evidence-constrained parameter can still have an exploratory scan range: see the separate range-basis and reason fields.

The first screen uses 45 one-factor cases, one reference and 32 joint Latin hypercube draws (seed 20261112), three harm laws and four policies over ten years. It leaves the original reference equations and historical caches intact. Read the [screen report](outputs/sensitivity-round1/REPORT.md), [complete results](outputs/sensitivity-round1/results.json) and [effect figure](outputs/sensitivity-round1/oat_screen.png). Scenarios without a positive closed mite-free reference are reported explicitly; results are conditional on that screen and are not field probabilities. The script executes the notebook's model definitions rather than a duplicate implementation.

```powershell
python sensitivity_round1.py --workers 4
```

Default notebook execution validates and displays the saved first-round result in section 15. Set **BEE_RUN_UNCERTAINTY=1** to recompute it within the notebook. This switch is independent of **BEE_RUN_HEAVY** for the previous experiments. A quick execution check is `python sensitivity_round1.py --smoke --workers 4`; smoke outputs do not replace the first-round result.

## Learned treatment policy

Section 16 of the notebook trains a treatment policy by batch Q-learning on 64 training draws and tests it on the 256 held-out draws of the paired ensemble. The notebook reads [rl_policy.json](outputs/cache/rl_policy.json) by default. Set `BEE_RUN_EXTENSIONS=small` or `BEE_RUN_EXTENSIONS=full` to rerun the experiment.

## Folder layout

| Path | Contents |
|---|---|
| `honeybee_varroa.ipynb` | Model, analyses, explorers and checks |
| `requirements.txt`, `requirements-tested.txt` | Python dependencies and the tested pins |
| `sensitivity_round1.py`, `sensitivity_ranges.json` | First sensitivity screen and its parameter ranges |
| `PARAMETER_PROVENANCE.md` | Parameter ledger: every value and its source |
| `report/` | `submission.typ` (source), `submission.pdf` (compiled report), `refs.bib`, `REPORT.md` (Markdown working text cited by the evidence map) and `refresh_report_figures.py` (rebuilds the `*-report.png` panels) |
| `docs/` | `ASSESSMENT_EVIDENCE.md` (criterion map) and `REFERENCE_AUDIT.md` (referencing audit) |
| `outputs/figures` | Figures written by the notebook, report panels and the policy animation |
| `outputs/cache` | Saved results of the heavy experiments |
| `outputs/sensitivity-round1` | Results of the first sensitivity screen |
| `tests/` | Notebook execution, regression and report-number tests |

The sensitivity script, its range file and the parameter ledger stay next to the notebook. The script fingerprints its own bytes and the range file to validate the saved screen, and the screen's report links the ledger by that path, so moving them would invalidate the saved results.
