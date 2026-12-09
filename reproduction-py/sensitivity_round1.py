"""Reproducible uncertainty screening using the notebook's actual model definitions.

No model equations are copied here. The CLI loads a restricted set of definitions
from the notebook without executing its figures or historical heavy experiments.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import platform
import sys
import time
import types
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed, parallel_config
from scipy.integrate import solve_ivp, trapezoid
from scipy.stats import qmc, spearmanr

ROOT = Path(__file__).resolve().parent
MODEL_NAMES = {
    "booton_rhs", "Booton", "mite_rhs", "Mites", "fitted_growth", "infestation",
    "initial_state", "with_brood_length", "seasonal_cuts", "integrate", "schedule",
    "Policy", "named_policy", "policy_run", "adaptive_clock", "_sample_pieces",
    "_threshold_intervals", "_outcome", "dip_outcomes", "finite_run",
}
CONSTANTS = {"TINY", "YEAR", "INTRO", "YEARS", "BASE", "COUPLINGS"}
_MODEL = None
_ORBITS = {}


def read_design(root=ROOT):
    return json.loads((Path(root) / "sensitivity_ranges.json").read_text(encoding="utf-8"))


def model_nodes(root=ROOT):
    notebook = json.loads((Path(root) / "honeybee_varroa.ipynb").read_text(encoding="utf-8"))
    nodes = []
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        tree = ast.parse("".join(cell["source"]))
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in MODEL_NAMES:
                nodes.append(node)
            elif isinstance(node, ast.Assign) and all(
                isinstance(target, ast.Name) and target.id in CONSTANTS for target in node.targets
            ):
                nodes.append(node)
    found = {node.name for node in nodes if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    if found != MODEL_NAMES:
        raise ValueError(f"Notebook model definitions missing: {MODEL_NAMES - found}")
    return nodes


def fingerprints(root=ROOT):
    root = Path(root)
    return {
        "model_sha256": hashlib.sha256("\n".join(ast.unparse(n) for n in model_nodes(root)).encode()).hexdigest(),
        "design_sha256": hashlib.sha256((root / "sensitivity_ranges.json").read_bytes()).hexdigest(),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }


def load_model(root=ROOT):
    module = types.ModuleType("_bee_sensitivity_model")
    sys.modules[module.__name__] = module
    ns = module.__dict__
    exec(
        "import numpy as np\nfrom dataclasses import dataclass, field, replace\n"
        "from scipy.integrate import solve_ivp\nfrom scipy.optimize import brentq\n",
        ns,
    )
    exec(compile(ast.fix_missing_locations(ast.Module(body=model_nodes(root), type_ignores=[])),
                 str(Path(root) / "honeybee_varroa.ipynb"), "exec"), ns)
    return ns


def baseline(design):
    return {p["key"]: p["baseline"] for p in design["parameters"]}


def transform(parameter, unit):
    if "values" in parameter:
        return parameter["values"][min(int(unit * len(parameter["values"])), len(parameter["values"]) - 1)]
    low, high = parameter["low"], parameter["high"]
    if parameter["scale"] == "log":
        return float(np.exp(np.log(low) + unit * np.log(high / low)))
    return float(low + unit * (high - low))


def make_cases(design, smoke=False):
    anchor = baseline(design)
    cases = [dict(id="baseline", kind="baseline", factor=None, level="reference", values=anchor)]
    for parameter in design["parameters"]:
        endpoints = parameter.get("values", [parameter.get("low"), parameter.get("high")])
        for level, value in enumerate(endpoints):
            if value == parameter["baseline"]:
                continue
            cases.append(dict(id=f"oat-{parameter['key']}-{level}", kind="oat",
                              factor=parameter["key"], level=value,
                              values={**anchor, parameter["key"]: value}))
    unit = qmc.LatinHypercube(d=len(design["parameters"]), seed=design["seed"]).random(design["joint_draws"])
    for index, row in enumerate(unit):
        cases.append(dict(id=f"joint-{index:03d}", kind="joint", factor=None, level=index,
                          values={p["key"]: transform(p, u) for p, u in zip(design["parameters"], row)}))
    if smoke:
        return [cases[0], next(c for c in cases if c["id"] == "oat-gamma-0"),
                next(c for c in cases if c["id"] == "oat-psi-0"), cases[-1]]
    return cases


def build_model(ns, values, design, coupling):
    bee_keys = ("L", "w", "alpha", "sigma", "m", "k", "gamma", "eps", "psi")
    bees = ns["Booton"](mu=0, **{k: values[k] for k in bee_keys})
    growth = ns["fitted_growth"](25000, values["period"], rate=values["growth_rate"],
                                 emergence=1 / values["capped_days"], delta=values["delta"])
    band = design["harm_intervals"][coupling]
    c = band["baseline"] if values["harm_position"] is None else (
        band["low"] + values["harm_position"] * (band["high"] - band["low"]))
    model = ns["Mites"](bees=bees, c=c, coupling=coupling, emergence=1 / values["capped_days"],
                         delta=values["delta"], delta_w=values["delta_w"],
                         invasion=growth["invasion"], offspring=growth["offspring"])
    return ns["with_brood_length"](model, values["brood_days"]), growth


def prepare_orbit(bees):
    """Close a mite-free yearly cycle; report extinction/nonclosure explicitly."""
    if bees in _ORBITS:
        return _ORBITS[bees]
    state = np.array([27000., 10000.])
    residual = None
    result = None
    # Allow more settling near weakly attracting/extinction boundaries.
    for block in range(4):
        warm = solve_ivp(bees.rhs, (0, 20 * 365), state, method="LSODA", rtol=1e-9,
                         atol=1e-9, max_step=14)
        if not warm.success:
            raise RuntimeError(warm.message)
        state = warm.y[:, -1]
        if not np.all(np.isfinite(state)) or np.min(state) < -1e-5:
            raise RuntimeError("Invalid mite-free warm-up state")
        if state.sum() < 1:
            result = (None, dict(status="mite_free_extinction", warmup_years=20 * (block + 1)))
            break
        annual = solve_ivp(bees.rhs, (0, 365), state, method="LSODA", rtol=1e-9,
                           atol=1e-9, max_step=7, dense_output=True)
        if not annual.success:
            raise RuntimeError(annual.message)
        residual = float(np.max(abs(annual.y[:, -1] - state)) / max(1., np.max(abs(state))))
        if residual < 1e-5:
            stats = dict(status="closed", warmup_years=20 * (block + 1), closure_relative=residual,
                         minimum_adults=float(annual.sol(np.arange(366))[:2].sum(0).min()))
            result = (annual.sol, stats)
            break
        state = annual.y[:, -1]
    if result is None:
        result = (None, dict(status="mite_free_cycle_not_closed", closure_relative=residual, warmup_years=80))
    _ORBITS[bees] = result
    return result


def policies(ns, values):
    efficacy, loss = values["efficacy"], values["loss"]
    return {
        "untreated": ns["named_policy"]("untreated", 0),
        "fixed_L2": ns["Policy"]("fixed", (245, 294), efficacy, loss=loss),
        **{label: ns["named_policy"]("adaptive", efficacy, loss=loss, trigger=values["trigger"],
             sampling_interval=int(values["interval"]), min_spacing_days=values["spacing"],
             max_pulses_per_year=cap) for label, cap in [("adaptive_A2", 2), ("adaptive_uncapped", np.inf)]},
    }


def add_metrics(run, result, phase, years):
    deficit = np.maximum(0., 1 - run["y"][:2].sum(0) / 1000.)
    # Attribute the unobserved remainder to failure after numerical extinction.
    result["adult_deficit_days"] = float(trapezoid(deficit, run["t"]) +
        max(0., phase + years * 365 - run["end"]) *
        (1. if run["floor_time"] is not None else 0.))
    result["time_observed_days"] = float(run["end"] - phase)
    return result


def evaluate_case(case, design, root, rtol=1e-7, sample=2.):
    global _MODEL
    if _MODEL is None:
        _MODEL = load_model(root)
    ns, values = _MODEL, case["values"]
    model, growth = build_model(ns, values, design, "ratio")
    orbit, orbit_info = prepare_orbit(model.bees)
    record = dict(**case, orbit=orbit_info, rows=[], growth=growth,
                  implied_reversion_fraction=values["alpha"] / values["sigma"],
                  peak_capacity=values["L"] * (1 + values["eps"]),
                  minimum_capacity=values["L"] * (1 - values["eps"]))
    if orbit is None:
        record["status"] = "excluded_no_positive_closed_mite_free_cycle"
        return record
    record["status"] = "evaluated"
    phase, years = values["phase"], design["years"]
    bees = orbit(phase % 365)
    zero_initial = np.r_[bees, 0., 0.]
    control_run, control = ns["finite_run"](model, ns["named_policy"]("untreated", 0), 0.,
        phase=phase, initial=zero_initial, years=years, rtol=rtol, sample=sample, sensitivity=True)
    record["mite_free_control"] = add_metrics(control_run, control, phase, years)
    for coupling in design["harm_intervals"]:
        scenario, _ = build_model(ns, values, design, coupling)
        initial = ns["initial_state"](bees, values["load"], scenario, scenario.brood(phase))
        for label, policy in policies(ns, values).items():
            run, result = ns["finite_run"](scenario, policy, values["load"], phase=phase,
                initial=initial, years=years, rtol=rtol, sample=sample, sensitivity=True)
            record["rows"].append(dict(coupling=coupling, policy=label, c=scenario.c,
                initial=initial.tolist(), **add_metrics(run, result, phase, years)))
    return record


def summaries(records, design):
    valid = [r for r in records if r["status"] == "evaluated"]
    joint = [r for r in valid if r["kind"] == "joint"]
    anchor = next(r for r in valid if r["kind"] == "baseline")
    policy_summary, oat, associations, ranking, definitions = [], [], [], [], []
    for coupling in design["harm_intervals"]:
        for policy in policies(load_model(), baseline(design)):
            pick = lambda record: next(row for row in record["rows"]
                                      if row["coupling"] == coupling and row["policy"] == policy)
            rows = [pick(r) for r in joint]
            policy_summary.append(dict(coupling=coupling, policy=policy, n=len(rows),
                collapses=sum(r["collapse_day"] is not None for r in rows),
                dips=sum(r["primary_dip"] for r in rows),
                median_adult_deficit_days=float(np.median([r["adult_deficit_days"] for r in rows])) if rows else None,
                median_pulses_per_year=float(np.median([r["pulses_per_year"] for r in rows])) if rows else None))
            for threshold in (500, 1000, 2000):
                for dwell in (0, 14, 30):
                    alternatives = [next(x for x in row["sensitivity"] if
                        x["threshold"] == threshold and x["persistence_days"] == dwell) for row in rows]
                    definitions.append(dict(coupling=coupling, policy=policy, threshold=threshold,
                        dwell=dwell, n=len(rows), dips=sum(x["operational_failure"] is not None for x in alternatives),
                        collapses=sum(x["collapse_day"] is not None for x in alternatives)))
            base_row = pick(anchor)
            for parameter in design["parameters"]:
                varied = [pick(r) for r in valid if r["kind"] == "oat" and r["factor"] == parameter["key"]]
                if not varied:
                    continue
                group = [base_row, *varied]
                oat.append(dict(coupling=coupling, policy=policy, factor=parameter["key"],
                    status=parameter["status"], span_adult_deficit_days=float(np.ptp([r["adult_deficit_days"] for r in group])),
                    evaluated_levels=len(varied), requested_levels=sum(r["kind"] == "oat" and
                        r["factor"] == parameter["key"] for r in records),
                    collapse_changed=len({r["collapse_day"] is not None for r in group}) > 1,
                    dip_changed=len({r["primary_dip"] for r in group}) > 1))
                x = [r["values"][parameter["key"]] for r in joint]
                y = [pick(r)["adult_deficit_days"] for r in joint]
                coefficient = None
                if len(x) >= 4 and np.ptp(x) and np.ptp(y):
                    coefficient = float(spearmanr(x, y).statistic)
                associations.append(dict(coupling=coupling, policy=policy, factor=parameter["key"],
                                         n=len(x), spearman=coefficient))
        wins = {label: 0 for label in ("fixed_L2", "adaptive_A2", "adaptive_uncapped")}
        for record in joint:
            rows = [r for r in record["rows"] if r["coupling"] == coupling and r["policy"] != "untreated"]
            # Co-winners within 0.1 deficit day; effort is reported, not hidden in this ranking.
            quality = lambda r: (r["collapse_day"] is not None, r["primary_dip"])
            best_quality = min(map(quality, rows))
            eligible = [r for r in rows if quality(r) == best_quality]
            best_deficit = min(r["adult_deficit_days"] for r in eligible)
            for row in eligible:
                if row["adult_deficit_days"] <= best_deficit + .1:
                    wins[row["policy"]] += 1
        ranking.append(dict(coupling=coupling, n=len(joint), co_wins=wins))
    return dict(joint_policy_summary=policy_summary, definition_policy_summary=definitions,
                oat_effects=oat, joint_associations=associations,
                conditional_policy_co_wins=ranking,
                excluded=[dict(id=r["id"], kind=r["kind"], values=r["values"], orbit=r["orbit"])
                          for r in records if r["status"] != "evaluated"],
                baseline_mite_free_dip=anchor["mite_free_control"]["primary_dip"])


def validate_run(records, design):
    ids = [r["id"] for r in records]
    if len(ids) != len(set(ids)):
        raise AssertionError("duplicate case IDs")
    count = 0
    for record in records:
        if record["status"] != "evaluated":
            continue
        assert len(record["rows"]) == 12
        assert record["orbit"]["closure_relative"] < 1e-5
        for row in record["rows"]:
            assert 0 <= row["adult_deficit_days"] <= design["years"] * 365 + 1e-4
            assert row["minimum_population"] >= -1e-5
            assert len(row["sensitivity"]) == 9
            count += 1
        for coupling in design["harm_intervals"]:
            rows = [r for r in record["rows"] if r["coupling"] == coupling]
            assert all(r["initial"] == rows[0]["initial"] for r in rows)
    return dict(case_ids_unique=True, rows_checked=count, paired_initial_states=True,
                nine_outcome_definitions=True, positive_closed_reference_checked=True)


def numerical_check(records, design, root):
    valid = [r for r in records if r["status"] == "evaluated"]
    # Cover each harm law, both dip outcomes if present, fixed and feedback policies.
    selected = [next(r for r in valid if r["kind"] == "baseline")]
    joint = [r for r in valid if r["kind"] == "joint"]
    if joint:
        selected += [joint[0], joint[-1]] if len(joint) > 1 else joint
    comparisons = []
    for old in selected:
        case = {k: old[k] for k in ("id", "kind", "factor", "level", "values")}
        new = evaluate_case(case, design, root, rtol=1e-9, sample=1.)
        if new["status"] != "evaluated":
            raise AssertionError("tighter rerun lost its mite-free reference")
        for a, b in zip(old["rows"], new["rows"]):
            collapse_agrees = (a["collapse_day"] is None) == (b["collapse_day"] is None)
            definitions_agree = all(x["dip_classification"] == y["dip_classification"]
                for x, y in zip(a["sensitivity"], b["sensitivity"]))
            day_error = abs(a["collapse_day"] - b["collapse_day"]) if a["collapse_day"] is not None and b["collapse_day"] is not None else 0.
            deficit_error = abs(a["adult_deficit_days"] - b["adult_deficit_days"])
            if not collapse_agrees or not definitions_agree or day_error > .5 or deficit_error > 1.:
                raise AssertionError(f"Numerical disagreement {old['id']} {a['coupling']} {a['policy']}")
            comparisons.append(dict(case=old["id"], coupling=a["coupling"], policy=a["policy"],
                collapse_day_error=day_error, adult_deficit_days_error=deficit_error,
                all_nine_classes_agree=definitions_agree))
    return dict(comparisons=comparisons, all_passed=True, tighter_rtol=1e-9, finer_sample_days=1.)


def write_report(payload, output):
    summary = payload["summary"]
    lines = ["# First uncertainty screen", "", "This is a scenario sensitivity experiment, not a fit or a field forecast.", "",
        f"Seed: {payload['design']['seed']}. Cases: {len(payload['records'])}; joint draws requested: {payload['design']['joint_draws']}; "
        f"excluded references: {len(summary['excluded'])}. All exclusions and their parameter sets are retained in results.json.", "",
        "## Joint scenarios", "", "Counts describe the evaluated scenarios, not probabilities for real colonies.", "",
        "| Harm law | Policy | Evaluated joint draws | Collapses | Dips | Median deficit days | Median pulses/colony-year |",
        "|---|---|---:|---:|---:|---:|---:|"]
    for row in summary["joint_policy_summary"]:
        deficit = "NA" if row["median_adult_deficit_days"] is None else f"{row['median_adult_deficit_days']:.2f}"
        pulses = "NA" if row["median_pulses_per_year"] is None else f"{row['median_pulses_per_year']:.2f}"
        lines.append(f"| {row['coupling']} | {row['policy']} | {row['n']} | {row['collapses']} | {row['dips']} | {deficit} | {pulses} |")
    lines += ["", "## One-factor screening", "", "For each factor, report the largest low/reference/high deficit-day span across the three harm laws and four policies. These are range-dependent effects, not Sobol indices.", "",
              "| Factor | Evaluated/requested nonreference levels | Maximum deficit-day span | Comparisons with changed collapse | Comparisons with changed dip |", "|---|---:|---:|---:|---:|"]
    factors = {}
    for row in summary["oat_effects"]:
        factors.setdefault(row["factor"], []).append(row)
    for factor, rows in sorted(factors.items(), key=lambda item: max(r["span_adult_deficit_days"] for r in item[1]), reverse=True):
        lines.append(f"| {factor} | {rows[0]['evaluated_levels']}/{rows[0]['requested_levels']} | {max(r['span_adult_deficit_days'] for r in rows):.2f} | {sum(r['collapse_changed'] for r in rows)} | {sum(r['dip_changed'] for r in rows)} |")
    lines += ["", "## Interpretation and limits", "",
        "- U/R/D labels and the provenance of every endpoint are in sensitivity_ranges.json and PARAMETER_PROVENANCE.md. Uniform or log-uniform coverage is a numerical design, not an empirical distribution.",
        "- Biological parameters alter the initial mite-free seasonal orbit. Each infected policy pair shares identical four-state initial counts; uninfected controls are retained. Draws without a positive closed reference are explicitly excluded, so joint results are conditional on that viability screen.",
        "- Fixed treatment dates 245/294 are retained without re-optimisation. Adaptive A2 has the same annual cap; uncapped treatment can spend more pulses. No unconditional best-policy claim follows.",
        "- Adult-deficit days integrate max(0,1-N/1000); after numerical extinction the remainder counts as full deficit. Integration uses sampled population (2 days, plus switch/pulse boundaries); minima are sampled, while threshold crossings use dense-output roots.",
        "- The round-1 growth anchor is exactly fitted to five phoretic days and r=0.021/day. It differs slightly from the original rounded gamma_m=8e-6, nu=1.42; the original model and historical caches remain unchanged.",
        "- Nine dip definitions are scored on each trajectory; per-definition counts are saved under definition_policy_summary. Recovery duration, horizon and brood-killing structural alternatives remain fixed/not run as explicitly listed in the design.",
        "- Joint Spearman associations are exploratory marginal associations in a small sample, saved in JSON. They are not causal effects, significance tests or variance decompositions.",
        "- The broad harm bands are scenario envelopes; historical hard October constraints are not empirical certainty of collapse. Perfect infestation observations, no immigration, and a separate effective brood window remain structural limitations.",
        "", "## Verification", "", f"Completed numerical comparisons: {len(payload['numerical_verification']['comparisons'])}. Tighter rtol=1e-9 and one-day output sampling must preserve all nine outcome classes, collapse times within 0.5 day and deficit integrals within 1 day.",
        "", "## Files", "", "- [Parameter marks, ranges and source caveats](../../PARAMETER_PROVENANCE.md)",
        "- [Executable range specification](../../sensitivity_ranges.json)",
        "- [All cases, outcomes and verification records](results.json)",
        "- [Range-dependent effects figure](oat_screen.png)",
        "", "## Reproduce", "", "```powershell", "python sensitivity_round1.py --workers 4", "```", "",
        "The CLI reads only model definitions from honeybee_varroa.ipynb. In the notebook, section 15 displays this result by default; set BEE_RUN_UNCERTAINTY=1 to recompute. Existing cached/full historical experiments are a separate switch."]
    (output / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    top = sorted(((k, max(r["span_adult_deficit_days"] for r in v)) for k, v in factors.items()), key=lambda x: x[1], reverse=True)[:12]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh([x[0] for x in reversed(top)], [x[1] for x in reversed(top)], color="#397b9a")
    ax.set(xlabel="Largest change in adult-deficit days", title="First screen: range-dependent one-factor effects")
    fig.tight_layout()
    fig.savefig(output / "oat_screen.png", dpi=150)
    plt.close(fig)


def run(root=ROOT, workers=4, smoke=False, output=None):
    root = Path(root)
    design = read_design(root)
    cases = make_cases(design, smoke)
    output = Path(output) if output else root / "outputs" / ("sensitivity-smoke" if smoke else "sensitivity-round1")
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    print(f"Starting {len(cases)} cases, 3 harm laws, 4 policies, {workers} workers", flush=True)
    with parallel_config(backend="loky", inner_max_num_threads=1):
        iterator = Parallel(n_jobs=workers, return_as="generator_unordered")(
            delayed(evaluate_case)(case, design, str(root)) for case in cases)
        records = []
        with (output / "progress.jsonl").open("w", encoding="utf-8") as checkpoint:
            for record in iterator:
                records.append(record)
                checkpoint.write(json.dumps(record, allow_nan=False) + "\n")
                checkpoint.flush()
                print(f"{len(records)}/{len(cases)} {record['id']} {record['status']} ({time.perf_counter()-started:.1f}s)", flush=True)
    records.sort(key=lambda r: next(i for i, c in enumerate(cases) if c["id"] == r["id"]))
    checks = validate_run(records, design)
    print("Checking representative trajectories at tighter accuracy", flush=True)
    numerical = numerical_check(records, design, str(root))
    payload = dict(schema_version=1, created_utc=datetime.now(timezone.utc).isoformat(), smoke=smoke,
        design=design, fingerprints=fingerprints(root), records=records, summary=summaries(records, design),
        checks=checks, numerical_verification=numerical,
        execution=dict(elapsed_seconds=time.perf_counter()-started, python=sys.version, platform=platform.platform(),
                       numpy=np.__version__, workers=workers,
                       packages={name: metadata.version(name) for name in ("numpy", "scipy", "joblib", "matplotlib")}))
    temporary = output / "results.tmp"
    temporary.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(output / "results.json")
    write_report(payload, output)
    print(f"Finished in {payload['execution']['elapsed_seconds']:.1f}s; {output}", flush=True)
    return payload


def read_result(root=ROOT):
    root = Path(root)
    result = json.loads((root / "outputs/sensitivity-round1/results.json").read_text(encoding="utf-8"))
    if result["fingerprints"] != fingerprints(root):
        raise ValueError("Round-1 result is stale: rerun sensitivity_round1.py")
    if result["smoke"]:
        raise ValueError("A smoke result cannot stand in for the first uncertainty screen")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("workers must be positive")
    run(workers=args.workers, smoke=args.smoke, output=args.output)
