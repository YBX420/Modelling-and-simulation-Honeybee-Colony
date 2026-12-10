FACTORIAL_COLUMNS = (
    "sample",
    "coupling",
    "phase",
    "policy",
    "dip_classification",
    "primary_dip",
    "time_to_collapse",
    "below_100_day",
    "collapse_day",
    "actions",
    "adult_loss",
    "followup_years",
)


def factorial_draw(draw, specs):
    model = draw_model(draw)
    efficacy = float(np.clip(0.95 + draw["offset"], 0, 1))
    initial = initial_state(bee_orbit(model.bees)(INTRO), draw["load"], model, model.brood(INTRO))
    rows = []
    for coupling, (lo, hi) in COUPLINGS.items():
        scenario = model.with_(coupling=coupling, c=lo + draw["harm"] * (hi - lo))
        traces = defaultdict(list)
        for spec in specs:
            policy = resolve_policy(spec, efficacy)
            result = None
            if policy.trigger is not None:
                # Identical sampling and jumps imply the same numerical trajectory.
                # Replay decisions on observed states to avoid integrating duplicates.
                known = traces[policy.sampling_interval, policy.fractions]
                for observations, previous in known:
                    accepts = adaptive_clock(policy)
                    if all(
                        accepts(day, measured) == applied for day, measured, applied in observations
                    ):
                        result = previous
                        break
                if result is None:
                    observations = []
                    _, result = finite_run(
                        scenario, policy, draw["load"], initial=initial, observation_log=observations
                    )
                    known.append((observations, result))
            else:
                _, result = finite_run(scenario, policy, draw["load"], initial=initial)
            row = dict(
                sample=draw["sample"], coupling=coupling, phase=INTRO, policy=spec["label"], **result
            )
            rows.append([row[key] for key in FACTORIAL_COLUMNS])
    return rows


def run_factorial(size):
    sample = draws(64 if size == "full" else 2)
    intervals = (14, 28, 56) if size == "full" else (28,)
    triggers = (1, 2, 3, 4) if size == "full" else (3,)
    specs = []
    for cap, loss, interval, trigger in product(
        (1, 2, 3, None), (0.0, 0.01, 0.02, 0.05), intervals, triggers
    ):
        spec = adaptive_spec(cap, loss, interval, trigger)
        specs.append(dict(spec, label=f"{spec['label']} · {interval}d · {trigger}/100"))
    for name, loss in product(
        ("soft", "harsh", "winter", "late_aug", "split"), (0.0, 0.01, 0.02, 0.05)
    ):
        specs.append(
            dict(
                label=f"{name}/{100 * loss:g}%",
                name=name,
                day=180 if name in ("soft", "harsh") else None,
                loss=loss,
            )
        )
    if N_WORKERS == 1:
        batches = [factorial_draw(draw, specs) for draw in sample]
    else:
        batches = Parallel(n_jobs=N_WORKERS, backend="loky", verbose=10)(
            delayed(factorial_draw)(draw, specs) for draw in sample
        )
    rows = [row for batch in batches for row in batch]
    return dict(
        draw_seed=SEED,
        draws=sample,
        specs=specs,
        columns=FACTORIAL_COLUMNS,
        rows=rows,
        summary=summaries([dict(zip(FACTORIAL_COLUMNS, row)) for row in rows]),
    )


def plot_factorial(result):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6), sharex=True, sharey="row", layout="constrained")
    maximum_loss = max(1.0, max(r["loss_per_year"] for r in result["summary"]))
    for coupling, panels in zip(COUPLINGS, axes.T):
        group = [r for r in result["summary"] if r["coupling"] == coupling]
        for metric, ax in zip(("collapse", "dip"), panels):
            points = ax.scatter(
                [r["pulses_per_year"] for r in group],
                [r[f"{metric}_fraction"] for r in group],
                c=[r["loss_per_year"] for r in group],
                cmap="cividis",
                s=14,
                vmin=0.0,
                vmax=maximum_loss,
            )
        panels[0].set_title(coupling.replace("_", " ").title())
        panels[1].set_xlabel("Pulses per follow-up year")
    fig.colorbar(points, ax=axes, label="Direct adult losses / year")
    axes[0, 0].set_ylabel("Collapse fraction")
    axes[1, 0].set_ylabel("Primary dip fraction")
    show_figure(fig, "policy_sweep")


factorial = cache_result("factorial", RUN_HEAVY, run_factorial)
plot_factorial(factorial)


# Outcome-definition sensitivity


DEFINITIONS = list(product((500.0, 1000.0, 2000.0), (0.0, 14.0, 30.0)))


def definition_counts(result):
    """Dips under each threshold and dwell time, from the ensemble's stored sensitivity outcomes."""
    counts = defaultdict(dict)
    for coupling, policy in product(COUPLINGS, [spec["label"] for spec in result["specs"]]):
        rows = [r for r in result["rows"] if r["coupling"] == coupling and r["policy"] == policy]
        for threshold, dwell in DEFINITIONS:
            counts[coupling, policy][threshold, dwell] = sum(
                next(
                    s
                    for s in r["sensitivity"]
                    if (s["threshold"], s["persistence_days"]) == (threshold, dwell)
                )["operational_failure"]
                is not None
                for r in rows
            )
    return counts


def ranking_reversals(counts, coupling):
    """Policy pairs whose strict ordering under the primary definition flips under another."""
    policies = [policy for k, policy in counts if k == coupling]
    flips = set()
    for left, right in combinations(policies, 2):
        base = np.sign(counts[coupling, left][1000.0, 14.0] - counts[coupling, right][1000.0, 14.0])
        for definition in DEFINITIONS:
            other = np.sign(counts[coupling, left][definition] - counts[coupling, right][definition])
            if base * other < 0:
                flips.add((left, right, definition))
    return sorted(flips)


def definition_table(result):
    counts = definition_counts(result)
    head = "| Coupling | Policy | " + " | ".join(f"{t:g}/{d:g}" for t, d in DEFINITIONS) + " |"
    lines = [head, "|---|---|" + "---:|" * len(DEFINITIONS)]
    for (coupling, policy), row in counts.items():
        lines.append(
            f"| {coupling} | {policy} | " + " | ".join(str(row[d]) for d in DEFINITIONS) + " |"
        )
    n = len({r["sample"] for r in result["rows"]})
    flips = {coupling: ranking_reversals(counts, coupling) for coupling in COUPLINGS}
    note = " ".join(
        f"{coupling}: {len(rows)} reversal(s)"
        + (" — " + "; ".join(f"{a} vs {b} at {t:g}/{d:g}" for a, b, (t, d) in rows) if rows else "")
        + "."
        for coupling, rows in flips.items()
    )
    return (
        "\n".join(lines) + f"\n\nDips out of {n} draws; columns are threshold (adults) / dwell (days). "
        f"Strict ranking reversals against the primary 1000/14 definition: {note}"
    )


display(Markdown(definition_table(ensemble)))


# Round-1 uncertainty screen: independent of RUN_HEAVY
from sensitivity_round1 import read_result, run as run_uncertainty

if os.environ.get("BEE_RUN_UNCERTAINTY") == "1":
    uncertainty_round1 = run_uncertainty(ROOT, workers=N_WORKERS)
else:
    uncertainty_round1 = read_result(ROOT)

screen_policies = {
    "untreated": "No treatment",
    "fixed_L2": "Calendar for protection, days 245 and 294",
    "adaptive_A2": "Monitor and treat, at most 2 a year",
    "adaptive_uncapped": "Monitor and treat, no limit",
}
screen_table = [
    "| Harm law | Strategy | Viable draws | Collapses | Dips | Median deficit days | "
    "Median treatments per colony-year |",
    "|---|---|---:|---:|---:|---:|---:|",
]
for row in uncertainty_round1["summary"]["joint_policy_summary"]:
    screen_table.append(
        f"| {HARM_TITLES[row['coupling']]} | {screen_policies[row['policy']]} | {row['n']} | "
        f"{row['collapses']} | {row['dips']} | {row['median_adult_deficit_days']:.2f} | "
        f"{row['median_pulses_per_year']:.2f} |"
    )
display(Markdown("\n".join(screen_table)))
display(Image(filename=str(ROOT / "outputs/sensitivity-round1/oat_screen.png")))
assert uncertainty_round1["numerical_verification"]["all_passed"]
