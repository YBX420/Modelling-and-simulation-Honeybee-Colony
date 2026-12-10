# Outcome regions and healthy-size sweep


def basin_point(task):
    size, load = task
    model = with_brood_length(BASE, 183)
    initial = initial_state(bee_orbit(BASE.bees)(INTRO) * size, load, model, model.brood(INTRO))
    return [
        dict(
            policy=policy.name,
            size=size,
            load=load,
            **finite_run(model, policy, load, size, initial=initial, sensitivity=True)[1],
        )
        for policy in legacy_policies(0.99)[1:]
    ]


def run_basins(size):
    ns, nl = (9, 13) if size == "full" else (3, 4)
    sizes = np.unique(np.r_[np.linspace(0.25, 1.5, ns), 1.0]).tolist()
    loads = np.linspace(0.5, 40, nl).tolist()
    tasks = list(product(sizes, loads))
    if N_WORKERS == 1:
        groups = [basin_point(task) for task in tasks]
    else:
        groups = Parallel(n_jobs=N_WORKERS, backend="loky", verbose=10)(
            delayed(basin_point)(task) for task in tasks
        )
    return dict(sizes=sizes, loads=loads, rows=[row for group in groups for row in group])


def plot_basins(result, shown=("harsh", "winter", "adaptive")):
    fig, axes = plt.subplots(
        1, len(shown), figsize=(10, 3.3), sharex=True, sharey=True, layout="constrained"
    )
    for ax, name in zip(axes, shown):
        rows = [r for r in result["rows"] if r["policy"] == name]
        grid = np.asarray([OUTCOMES.index(r["dip_classification"]) for r in rows])
        ax.pcolormesh(
            result["loads"],
            result["sizes"],
            grid.reshape(len(result["sizes"]), -1),
            cmap=ListedColormap(OUTCOME_COLORS),
            vmin=-0.5,
            vmax=3.5,
            shading="nearest",
        )
        ax.axhline(1, color="white", ls="--", lw=0.8)
        ax.set(title=POLICY_LABELS[name], xlabel="Initial mites / 100 adults")
    axes[0].set_ylabel("Starting size / healthy size")
    others = "  ·  ".join(
        POLICY_LABELS[p.name].lower() for p in legacy_policies(0.99)[1:] if p.name not in shown
    )
    fig.legend(
        handles=[Patch(color=c, label=OUTCOME_LABELS[k]) for k, c in zip(OUTCOMES, OUTCOME_COLORS)],
        loc="outside lower center",
        ncols=4,
        fontsize=8,
        title=f"Not shown (collapse almost everywhere): {others}",
        title_fontsize=8,
    )
    show_figure(fig, "basins")


def load_policy(policy, loads, refinements):
    model = with_brood_length(BASE, 183)

    def evaluate(load):
        return dict(load=float(load), **finite_run(model, policy, load, sensitivity=True)[1])

    rows = [evaluate(load) for load in loads]
    switches = []
    for left, right in zip(rows[:-1], rows[1:]):
        if left["primary_dip"] == right["primary_dip"]:
            continue
        a, b = left, right
        for _ in range(refinements):
            mid = evaluate((a["load"] + b["load"]) / 2)
            if mid["primary_dip"] == a["primary_dip"]:
                a = mid
            else:
                b = mid
        switches.append([a, b])
    return dict(policy=policy.name, rows=rows, primary_switches=switches)


def run_load(size):
    if size == "full":
        loads = np.unique(
            np.r_[np.geomspace(0.01, 0.5, 9), np.linspace(0.5, 40, 13), np.linspace(1, 5, 41)]
        )
    else:
        loads = np.array([0.01, 0.1, 0.5, 1.0, 1.6, 1.7, 2.0, 4.0, 5.0, 10.0, 40.0])
    policies = legacy_policies(0.99)
    arguments = (loads, 12 if size == "full" else 3)
    if N_WORKERS == 1:
        result = [load_policy(policy, *arguments) for policy in policies]
    else:
        result = Parallel(n_jobs=min(N_WORKERS, len(policies)), backend="loky", verbose=10)(
            delayed(load_policy)(policy, *arguments) for policy in policies
        )
    return dict(rows=result)


def plot_load(result):
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for index, entry in enumerate(result["rows"]):
        rows = entry["rows"]
        for label, color in zip(OUTCOMES, OUTCOME_COLORS):
            loads = [r["load"] for r in rows if r["dip_classification"] == label]
            ax.scatter(loads, [index] * len(loads), color=color, s=19)
        for a, b in entry["primary_switches"]:
            ax.plot((a["load"] + b["load"]) / 2, index + 0.3, "v", color=".25", ms=5)
    ax.axvline(3, color="#009E73", ls=":")
    ax.text(3.1, len(result["rows"]) - 0.45, "monitoring threshold", fontsize=8, color="#009E73")
    ax.set(
        xscale="log",
        xlabel="Phoretic mites / 100 adults at introduction (day 125)",
        yticks=range(len(result["rows"])),
        yticklabels=[POLICY_LABELS[r["policy"]] for r in result["rows"]],
        ylim=(-0.6, len(result["rows"]) - 0.2),
    )
    used = {r["dip_classification"] for entry in result["rows"] for r in entry["rows"]}
    ax.legend(
        handles=[
            Patch(color=c, label=OUTCOME_LABELS[k])
            for k, c in zip(OUTCOMES, OUTCOME_COLORS)
            if k in used
        ]
        + [plt.Line2D([], [], ls="", marker="v", color=".25", label="dip status changes")],
        ncols=4,
        fontsize=8,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.2),
        frameon=False,
    )
    show_figure(fig, "healthy_load")


if RUN_HEAVY != "small":
    basins = cache_result("basins", RUN_HEAVY, run_basins)
    plot_basins(basins)


load = cache_result("load", RUN_HEAVY, run_load)
plot_load(load)


# Paired Martin growth anchor and sensitivity


GROWTH_ANCHOR_DAYS = 128


GROWTH_TARGET = 12.0


def growth_pair(model):
    anchor = with_brood_length(model, GROWTH_ANCHOR_DAYS)
    orbit = bee_orbit(model.bees)

    def multiplier(offspring):
        return rho(mite_monodromy(anchor.with_(offspring=offspring), orbit))

    fitted = brentq(lambda offspring: multiplier(offspring) - GROWTH_TARGET, 1.0, model.offspring)
    return model.with_(offspring=fitted), [multiplier(model.offspring), multiplier(fitted)]


def growth_draw(draw):
    baseline = draw_model(draw)
    benchmark, anchor = growth_pair(baseline)
    models = {"baseline": baseline, "benchmark": benchmark}
    orbit = bee_orbit(baseline.bees)
    initial = initial_state(orbit(INTRO), draw["load"], baseline, baseline.brood(INTRO))
    efficacy = float(np.clip(0.95 + draw["offset"], 0, 1))
    rows = []
    for (coupling, (lo, hi)), spec, (arm, model) in product(
        COUPLINGS.items(), original_specs(), models.items()
    ):
        scenario = model.with_(coupling=coupling, c=lo + draw["harm"] * (hi - lo))
        _, result = finite_run(scenario, resolve_policy(spec, efficacy), draw["load"], initial=initial)
        rows.append(
            dict(sample=draw["sample"], coupling=coupling, policy=spec["label"], arm=arm, **result)
        )
    calibration = dict(
        anchor=anchor,
        initial=initial.tolist(),
        offspring=[baseline.offspring, benchmark.offspring],
        multiplier_at_brood=[rho(mite_monodromy(model, orbit)) for model in models.values()],
    )
    return dict(draw, **calibration), rows


def growth_curve(points):
    benchmark, _ = growth_pair(BASE)
    lengths = np.linspace(128, 183, points)
    return dict(
        brood_days=lengths.tolist(),
        target=GROWTH_TARGET,
        anchor_day=GROWTH_ANCHOR_DAYS,
        baseline=[rho(mite_monodromy(with_brood_length(BASE, length))) for length in lengths],
        benchmark=[rho(mite_monodromy(with_brood_length(benchmark, length))) for length in lengths],
    )


def run_growth(size):
    sample = sensitivity_draws(size)
    if N_WORKERS == 1:
        batches = [growth_draw(draw) for draw in sample]
    else:
        batches = Parallel(n_jobs=N_WORKERS, backend="loky", verbose=10)(
            delayed(growth_draw)(draw) for draw in sample
        )
    rows = [row for _, batch in batches for row in batch]
    summary = []
    for arm, coupling, spec in product(("baseline", "benchmark"), COUPLINGS, original_specs()):
        group = [
            r for r in rows if (r["arm"], r["coupling"], r["policy"]) == (arm, coupling, spec["label"])
        ]
        summary.append(dict(arm=arm, coupling=coupling, policy=spec["label"], **summarise(group)))
    return dict(
        draw_seed=SEED,
        source_draw_count=256,
        selection="second draw in each four sorted by brood length",
        draws=[draw for draw, _ in batches],
        rows=rows,
        summary=summary,
        curve=growth_curve(25 if size == "full" else 9),
    )


# Growth curves and paired policy summaries


def plot_growth(result):
    curve = result["curve"]
    fig, ax = plt.subplots(figsize=(7, 3.5))
    for arm, label in (("baseline", "Baseline growth"), ("benchmark", "Martin-anchored growth")):
        ax.plot(curve["brood_days"], curve[arm], label=label)
    ax.scatter(
        curve["anchor_day"],
        curve["target"],
        marker="D",
        color=".2",
        zorder=3,
        label="Martin at 128 days",
    )
    ax.set(xlabel="Brood season (days)", ylabel="Annual mite multiplier")
    ax.legend()
    show_figure(fig, "growth_multiplier")
    fig, axes = plt.subplots(1, 3, figsize=(11, 4), sharey=True, layout="constrained")
    for coupling, ax in zip(COUPLINGS, axes):
        for arm, offset, color in (("baseline", -0.18, "#0072B2"), ("benchmark", 0.18, "#E69F00")):
            rows = [r for r in result["summary"] if r["coupling"] == coupling and r["arm"] == arm]
            ax.bar(
                np.arange(len(rows)) + offset,
                [r["dip_fraction"] for r in rows],
                width=0.35,
                color=color,
                label=arm,
            )
        ax.set(title=coupling.replace("_", " ").title(), xticks=np.arange(len(rows)))
        ax.set_xticklabels([r["policy"] for r in rows], rotation=50, ha="right", fontsize=8)
    axes[0].set_ylabel("Primary dip fraction")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2)
    show_figure(fig, "growth_sensitivity")


def growth_table(result):
    lines = [
        "| Coupling | Policy | No dip | Recovered | Alive unrecovered | Collapsed | Primary dips | Pulses/year | Adults lost/year |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    lookup = {(r["coupling"], r["policy"], r["arm"]): r for r in result["summary"]}
    for coupling, spec in product(COUPLINGS, original_specs()):
        name = spec["label"]
        a, b = (lookup[coupling, name, arm] for arm in ("baseline", "benchmark"))
        outcomes = " | ".join(f"{a['outcomes'][label]} → {b['outcomes'][label]}" for label in OUTCOMES)
        lines.append(
            f"| {coupling} | {name} | {outcomes} | "
            f"{a['dip_count']} → {b['dip_count']} | {a['pulses_per_year']:.2f} → {b['pulses_per_year']:.2f} | "
            f"{a['loss_per_year']:.0f} → {b['loss_per_year']:.0f} |"
        )
    display(Markdown("\n".join(lines)))


growth = cache_result("growth", RUN_HEAVY, run_growth)
plot_growth(growth)
growth_table(growth)
