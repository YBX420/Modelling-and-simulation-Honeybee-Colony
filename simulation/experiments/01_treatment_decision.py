# Run settings
import os

RUN_HEAVY = os.environ.get("BEE_RUN_HEAVY", "cached")  # cached | small | full
N_WORKERS = int(os.environ.get("BEE_WORKERS", min(12, os.cpu_count() or 1)))
SEED = 20261106
SHOW_WIDGETS = os.environ.get("BEE_SKIP_WIDGETS") != "1"


# Settings and display
import json
import platform
import sys
import warnings
from collections import defaultdict
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from importlib import metadata
from io import BytesIO
from itertools import combinations, product
from pathlib import Path
from time import perf_counter

import matplotlib.pyplot as plt
import numpy as np
from IPython.display import Image, Markdown, display
from joblib import Parallel, delayed
from matplotlib.animation import FuncAnimation, PillowWriter, writers
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from scipy.integrate import solve_ivp, trapezoid
from scipy.linalg import expm
from scipy.optimize import brentq, fsolve, root
from scipy.stats import qmc

from colony_model import (
    BASE,
    Booton,
    COUPLINGS,
    Counted,
    INTRO,
    Khoury,
    Mites,
    ORBIT_CACHE,
    Policy,
    TINY,
    TREATED_ORBITS,
    YEAR,
    YEARS,
    _healthy_bees,
    _outcome,
    _sample_pieces,
    _solve,
    _threshold_intervals,
    _transition,
    _treated_bees,
    adaptive_clock,
    bee_orbit,
    booton_rhs,
    dip_outcomes,
    finite_run,
    fitted_growth,
    healthy_orbit,
    infestation,
    initial_state,
    integrate,
    khoury_rhs,
    mite_monodromy,
    mite_rhs,
    named_policy,
    policy_run,
    reference,
    rho,
    rk4,
    schedule,
    seasonal_cuts,
    shoot_treated_bees,
    with_brood_length,
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = Path(os.environ.get("BEE_OUTPUTS", ROOT / "outputs")).resolve()
CACHE, FIGURES = ROOT / "outputs" / "cache", OUTPUTS / "figures"
CACHE.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)
if RUN_HEAVY not in {"cached", "small", "full"} or N_WORKERS < 1:
    raise ValueError("Choose cached, small or full and at least one worker")

try:
    import ipywidgets as widgets
except ImportError:
    widgets = None

plt.style.use("tableau-colorblind10")
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.autolayout": False,
        "savefig.dpi": 125,
    }
)


THOUSANDS = FuncFormatter(lambda x, _: f"{x:,.0f}")


def show_figure(fig, name=None):
    if name is None:
        buffer = BytesIO()
        fig.savefig(buffer, format="png", bbox_inches="tight")
        display(Image(data=buffer.getvalue()))
    else:
        path = FIGURES / f"{name}.png"
        fig.savefig(path, bbox_inches="tight")
        display(Image(filename=str(path)))
    plt.close(fig)


def widget_panel(function, controls):
    if SHOW_WIDGETS and widgets is not None:

        def redraw(**settings):
            show_figure(function(**settings))

        display(widgets.VBox(list(controls.values())), widgets.interactive_output(redraw, controls))


def slider(minimum, maximum, step, value, label, *, integer=False):
    kind = widgets.IntSlider if integer else widgets.FloatSlider
    return kind(
        min=minimum, max=maximum, step=step, value=value, description=label, continuous_update=False
    )


# Identify the equations and outcome rules behind each cached experiment.


FINGERPRINTED = (
    "mite_rhs",
    "simulate",
    "integrate",
    "policy_run",
    "adaptive_clock",
    "finite_run",
    "dip_outcomes",
    "resolve_policy",
    "draw_model",
    "fitted_growth",
    "initial_state",
    "policy_draw",
    "draws",
    "search_protection_days",
    "run_finite_fixed",
)


def code_fingerprint(names=FINGERPRINTED):
    """Hash the normalised source of the model and outcome functions used by the experiments.

    ast.unparse removes comments and formatting, so the fingerprint changes only when code does.
    """
    import ast
    import hashlib

    paths = [ROOT / "colony_model.py", *sorted((ROOT / "experiments").glob("*.py"))]
    found = {}
    for path in paths:
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
                found[node.name] = ast.unparse(node)
    text = "\n".join(found[name] for name in sorted(names))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def experiment_settings(name):
    reference = Booton(mu=0, eps=0.6, psi=172) if name == "timing" else BASE
    settings = dict(calendar_days=YEAR, reference=asdict(reference))
    if name in {
        "basins",
        "load",
        "ensemble",
        "matched",
        "factorial",
        "introduction",
        "growth",
        "finite_fixed",
    }:
        settings["finite_load"] = dict(
            years=YEARS,
            collapse_floor=1.0,
            effectively_dead_adults=100.0,
            dip_threshold=1000.0,
            dip_days=14.0,
            recovery_days=30.0,
            introduction_days=INTRO_DAYS if name in {"introduction", "finite_fixed"} else [INTRO],
            method="LSODA",
            rtol=1e-7,
            sample_days=2.0,
            max_step_days=14.0,
        )
    return settings


def cache_result(name, size, run):
    """Load a saved experiment, or run it and save it in full mode.

    A cached result must carry the current experiment settings. Caches written after
    the fingerprint was introduced also record a hash of the model code and warn if it changed.
    """
    path = CACHE / f"{name}.json"
    if size == "cached":
        result = json.loads(path.read_text(encoding="utf-8"))
        expected = json.loads(json.dumps(experiment_settings(name)))
        if result.get("settings") != expected:
            raise RuntimeError(
                f"{path.name} was produced with different settings; rerun in small or full mode"
            )
        saved = result.get("code_fingerprint")
        if saved is not None and saved != code_fingerprint():
            warnings.warn(
                f"{path.name} was produced by different model code; rerun in full mode to refresh it"
            )
        return result
    started = perf_counter()
    result = run(size)
    result["settings"] = experiment_settings(name)
    result["code_fingerprint"] = code_fingerprint()
    workers = (
        1 if name in {"timing", "invasion"} else min(N_WORKERS, 7) if name == "load" else N_WORKERS
    )
    result["execution"] = dict(
        size=size,
        workers=workers,
        configured_workers=N_WORKERS,
        seconds=perf_counter() - started,
        machine=platform.platform(),
        processor=platform.processor(),
        logical_cpus=os.cpu_count(),
        date=datetime.now(timezone.utc).isoformat(),
        python=platform.python_version(),
        packages={
            package: metadata.version(package) for package in ("numpy", "scipy", "matplotlib", "joblib")
        },
    )
    if size == "full":
        temp = path.with_suffix(".tmp")
        temp.write_text(
            json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
            encoding="utf-8",
        )
        temp.replace(path)
    return result


# Life cycles of the bee and the mite, and what the model keeps of them
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


def _box(ax, x, y, text, fc, w=1.9, h=0.62, fs=8.6, ec=".35", ls="-"):
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.12",
            fc=fc,
            ec=ec,
            lw=1.0,
            ls=ls,
        )
    )
    ax.text(x, y, text, ha="center", va="center", fontsize=fs)


def _arrow(ax, a, b, text="", at=None, color=".25", rad=0.0, fs=7.8, ls="-", ha="center", lw=1.3):
    ax.add_patch(
        FancyArrowPatch(
            a,
            b,
            arrowstyle="-|>",
            mutation_scale=11,
            color=color,
            lw=lw,
            ls=ls,
            connectionstyle=f"arc3,rad={rad}",
            shrinkA=2,
            shrinkB=2,
        )
    )
    if text:
        ax.text(
            *(at or ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)),
            text,
            fontsize=fs,
            color=color,
            ha=ha,
            va="center",
        )


def life_cycle_figure():
    fig, (bee, mite) = plt.subplots(1, 2, figsize=(12.5, 4.6), layout="constrained")
    BROOD, ADULT, MITE = "#f3ead7", "#e5f1fa", "#f9e0cf"
    # (a) worker bee
    bee.set(xlim=(0, 10), ylim=(0, 6.2), title="(a) Worker honeybee")
    stages = [
        (1.4, 4.9, "egg\n3 days"),
        (4.0, 4.9, "open larva\n6 days"),
        (6.6, 4.9, "capped pupa\n12 days"),
    ]
    for x, y, t in stages:
        _box(bee, x, y, t, BROOD, w=2.0)
    _arrow(bee, (2.4, 4.9), (3.0, 4.9))
    _arrow(bee, (5.0, 4.9), (5.6, 4.9))
    _box(bee, 3.0, 2.3, "hive worker\n(nurse, builder)", ADULT, w=2.3)
    _box(bee, 7.2, 2.3, "forager\n(flies out)", ADULT, w=2.1)
    _arrow(bee, (6.6, 4.55), (3.6, 2.65), "eclosion:\nadult emerges", (5.6, 3.65), rad=-0.15)
    _arrow(bee, (4.15, 2.3), (6.15, 2.3), "recruitment", (5.15, 2.55))
    _arrow(bee, (7.2, 1.95), (7.2, 0.6), "death while\nforaging", (7.4, 1.25), ha="left")
    bee.text(
        0.3,
        3.85,
        "queen lays the eggs;\nher laying rate peaks\nin midsummer",
        fontsize=7.4,
        color=".3",
        ha="left",
        va="center",
    )
    bee.add_patch(
        FancyBboxPatch(
            (0.25, 4.25), 7.6, 1.3, boxstyle="round,pad=0.02", fc="none", ec="#8c6d31", ls="--", lw=1
        )
    )
    bee.text(
        4.05,
        5.8,
        "brood: not a model state, enters only as the eclosion rate",
        fontsize=7.8,
        color="#8c6d31",
        ha="center",
    )
    bee.add_patch(
        FancyBboxPatch(
            (1.6, 1.55), 7.1, 1.55, boxstyle="round,pad=0.02", fc="none", ec="#1f4e79", ls="--", lw=1
        )
    )
    bee.text(
        5.15, 1.3, "adults: the two bee states of the model", fontsize=7.8, color="#1f4e79", ha="center"
    )
    # (b) Varroa mite
    mite.set(xlim=(0, 10), ylim=(0, 6.2), title="(b) Varroa mite (female)")
    _box(mite, 2.2, 4.6, "phoretic mite\nrides and feeds\non adult bees", MITE, w=2.5, h=0.95)
    _box(mite, 7.6, 4.6, "brood mite\nsealed in a capped\ncell, lays eggs", MITE, w=2.6, h=0.95)
    _arrow(mite, (3.5, 4.85), (6.25, 4.85), "enters a larval cell\njust before capping", (4.9, 5.45))
    _arrow(
        mite, (6.25, 4.3), (3.5, 4.3), "emerges with the new bee,\nwith its mated daughters", (4.9, 3.7)
    )
    _arrow(mite, (2.2, 4.1), (2.2, 2.9), "dies or falls\noff the bee", (2.4, 3.45), ha="left")
    _box(
        mite,
        7.6,
        2.6,
        "winter brood break:\nno cells to enter, so every\nmite is phoretic and none breed",
        "white",
        w=3.2,
        h=1.0,
        fs=7.8,
        ls=":",
    )
    _box(
        mite,
        2.6,
        1.6,
        "mites shorten the lives\nof the adult bees they feed on",
        "white",
        w=3.6,
        h=0.8,
        fs=7.8,
        ls=":",
    )
    mite.text(
        5.0,
        0.6,
        "Both mite stages are model states; harm to bees and the brood break couple them to the colony.",
        ha="center",
        fontsize=7.6,
        color=".3",
    )
    for ax in (bee, mite):
        ax.axis("off")
    return fig


show_figure(life_cycle_figure(), "life_cycle")
