# Harm calibration against field observations


OCTOBER, SPRING, JULY = 295, YEAR + 104, 181
SURVIVE_LOADS, COLLAPSE_LOADS = (3, 6, 10, 11), (20, 49, 72, 84)
GOTLAND_MITES, AUTUMN_MITES = (36, 89), (2000, 3600)
THIRD_WINTER = (JULY // YEAR * YEAR + 2 * YEAR + 288, JULY // YEAR * YEAR + 3 * YEAR + 104)
CALIBRATION_MODEL = BASE.with_(seasonal=True)  # 183-day brood season, 105 to 288


def autumn_collapse(model, percent=None, mites=None):
    """Broodless late-October start on the healthy orbit; did adults fall below 1,000 by 15 April?"""
    bees = bee_orbit(model.bees)(OCTOBER)
    state = (
        initial_state(bees, percent, model, brood=False)
        if mites is None
        else np.r_[bees, float(mites), 0.0]
    )
    return simulate(model, state, (OCTOBER, SPRING), sample=7)["collapse"] is not None


def gotland_run(model, mites):
    """July introduction of a total mite count on the growing mode; first 1,000-adult crossing."""
    state = initial_state(bee_orbit(model.bees)(JULY), 1.0, model, brood=True)
    state[2:] *= mites / state[2:].sum()
    run = simulate(model, state, (JULY, JULY + 4 * YEAR), sample=7)
    return run["collapse"]


def harm_edge(collapses, low, high, steps):
    """Bisect in log c for the switch to collapse; return the last survivor and first collapse."""
    if collapses(low) or not collapses(high):
        raise ValueError("bracket does not contain the calibration edge")
    for _ in range(steps):
        middle = np.sqrt(low * high)
        low, high = (low, middle) if collapses(middle) else (middle, high)
    return float(low), float(high)


def calibrate_coupling(coupling, size):
    full = size == "full"
    # Even the reduced grid needs enough bisections to resolve the quoted harm intervals.
    steps, interior = (30, 9) if full else (12, 3)
    scale = 10.0 if coupling == "mass_action" else 1.0
    model = lambda c: CALIBRATION_MODEL.with_(coupling=coupling, c=c)
    bounds = (0.01 * scale, 2.0 * scale)
    upper = harm_edge(lambda c: autumn_collapse(model(c), max(SURVIVE_LOADS)), *bounds, steps)[0]
    lower = harm_edge(lambda c: autumn_collapse(model(c), min(COLLAPSE_LOADS)), *bounds, steps)[1]
    band = np.geomspace(lower, upper, interior) if lower < upper else np.array([])
    interior_ok = all(
        not autumn_collapse(model(c), load) for c in band for load in SURVIVE_LOADS
    ) and all(autumn_collapse(model(c), load) for c in band for load in COLLAPSE_LOADS)
    lethal = {
        str(count): harm_edge(
            lambda c: autumn_collapse(model(c), mites=count), bounds[0], 50.0 * scale, steps
        )[1]
        for count in AUTUMN_MITES
    }
    gotland = [
        dict(c=float(c), mites=count, collapse_day=gotland_run(model(c), count))
        for c in (band[[0, len(band) // 2, -1]] if band.size else ())
        for count in GOTLAND_MITES
    ]
    for row in gotland:
        day = row["collapse_day"]
        row["third_winter"] = day is not None and THIRD_WINTER[0] <= day <= THIRD_WINTER[1]
    bees = bee_orbit(CALIBRATION_MODEL.bees)(OCTOBER).sum()
    return dict(
        coupling=coupling,
        october_band=[lower, upper],
        interior_checked=len(band),
        interior_ok=bool(interior_ok),
        lethal_autumn_c=lethal,
        lethal_autumn_per_100={str(count): float(100 * count / bees) for count in AUTUMN_MITES},
        gotland=gotland,
        scenario_band=list(COUPLINGS[coupling]),
    )


def calibration_grid(size):
    """Outcome map over harm and late-October load for the figure."""
    loads = SURVIVE_LOADS + (15, 17) + COLLAPSE_LOADS
    grid = []
    ranges = {"ratio": (0.03, 0.6), "mass_phoretic": (0.1, 3.0), "mass_action": (0.3, 8.0)}
    for coupling in COUPLINGS:
        values = np.geomspace(*ranges[coupling], 25 if size == "full" else 5)
        tasks = [(coupling, float(c), load) for c in values for load in loads]
        outcome = Parallel(n_jobs=N_WORKERS, backend="loky")(
            delayed(autumn_collapse)(CALIBRATION_MODEL.with_(coupling=k, c=c), load)
            for k, c, load in tasks
        )
        grid += [
            dict(coupling=k, c=c, load=load, collapse=bool(hit))
            for (k, c, load), hit in zip(tasks, outcome)
        ]
    return grid


def run_calibration(size):
    couplings = Parallel(n_jobs=min(N_WORKERS, 3), backend="loky")(
        delayed(calibrate_coupling)(coupling, size) for coupling in COUPLINGS
    )
    return dict(
        october_day=OCTOBER,
        spring_day=SPRING,
        third_winter=list(THIRD_WINTER),
        couplings=couplings,
        grid=calibration_grid(size),
    )


def gotland_days(rows):
    days = [row["collapse_day"] for row in rows if row["collapse_day"] is not None]
    survivors = len(rows) - len(days)
    text = f"collapse on days {min(days):,.0f}–{max(days):,.0f}" if days else "no collapse"
    return text + (f", {survivors} survive" if survivors and days else "")


def calibration_table(result):
    rows = {row["coupling"]: row for row in result["couplings"]}
    names = {
        "ratio": "Ratio",
        "mass_phoretic": "Phoretic mass",
        "mass_action": "Total-mite mass action",
    }
    head = "| Target | Source | " + " | ".join(names[k] for k in COUPLINGS) + " |"
    lines = [head, "|---|---|" + "---|" * len(COUPLINGS)]
    fmt = lambda x: f"{x:.3g}"
    cells = lambda f: " | ".join(f(rows[k]) for k in COUPLINGS)
    lines.append(
        "| ≤11/100 in late October survives to 15 April | Gatien and Currie 2003 | "
        + cells(lambda r: f"$c\\le{fmt(r['october_band'][1])}$")
        + " |"
    )
    lines.append(
        "| ≥20/100 in late October falls below 1,000 adults | Currie and Gatien 2006; Genersch et al. 2010 | "
        + cells(lambda r: f"$c\\ge{fmt(r['october_band'][0])}$")
        + " |"
    )
    lines.append(
        "| October-only interval (interior checked) | Both rows | "
        + cells(
            lambda r: (
                f"{fmt(r['october_band'][0])}–{fmt(r['october_band'][1])} "
                f"({'pass' if r['interior_ok'] else 'FAIL'})"
            )
        )
        + " |"
    )
    lines.append(
        "| Scenario band used in the ensembles | Design | "
        + cells(lambda r: f"{r['scenario_band'][0]:g}–{r['scenario_band'][1]:g}")
        + " |"
    )
    for count in AUTUMN_MITES:
        per100 = rows["ratio"]["lethal_autumn_per_100"][str(count)]
        lines.append(
            f"| {count:,} autumn mites ({per100:.1f}/100) lethal by spring | Martin 2001, model | "
            + cells(
                lambda r: (
                    f"needs $c\\ge{fmt(r['lethal_autumn_c'][str(count)])}$ · "
                    + (
                        "compatible"
                        if r["lethal_autumn_c"][str(count)] <= r["october_band"][1]
                        else "incompatible"
                    )
                )
            )
            + " |"
        )
    window = "–".join(f"{day:,}" for day in result["third_winter"])
    lines.append(
        f"| 36–89 July mites collapse in the third winter (days {window}) | Fries et al. 2006 | "
        + cells(
            lambda r: (
                gotland_days(r["gotland"])
                + " · "
                + ("compatible" if any(g["third_winter"] for g in r["gotland"]) else "incompatible")
            )
        )
        + " |"
    )
    return "\n".join(lines)


def plot_calibration(result):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5), sharey=True, layout="constrained")
    bands = {row["coupling"]: row for row in result["couplings"]}
    for ax, coupling in zip(axes, COUPLINGS):
        cells = [g for g in result["grid"] if g["coupling"] == coupling]
        c_values = sorted({g["c"] for g in cells})
        loads = sorted({g["load"] for g in cells})
        # largest late-October load the colony still survives, and smallest load that kills it
        survive = []
        for c in c_values:
            ok = [g["load"] for g in cells if g["c"] == c and not g["collapse"]]
            survive.append(max(ok) if ok else np.nan)
        ax.step(c_values, survive, where="mid", color="black", lw=1.8, label="Largest survivable load")
        ax.fill_between(c_values, survive, 100, step="mid", color="#222222", alpha=0.12, lw=0)
        ax.fill_between(c_values, 1, survive, step="mid", color="#56B4E9", alpha=0.18, lw=0)
        ax.axhline(11, color="#0072B2", ls="--", lw=1.1)
        ax.axhline(20, color="#D55E00", ls="--", lw=1.1)
        lo, hi = bands[coupling]["october_band"]
        ax.axvspan(lo, hi, color="#009E73", alpha=0.3, lw=0, label="Meets both October targets")
        s_lo, s_hi = bands[coupling]["scenario_band"]
        ax.plot(
            [s_lo, s_hi],
            [70, 70],
            color="#E69F00",
            lw=4,
            solid_capstyle="butt",
            label="Scenario band used",
        )
        row = bands[coupling]
        xs = [row["lethal_autumn_c"][k] for k in ("2000", "3600")]
        ys = [row["lethal_autumn_per_100"][k] for k in ("2000", "3600")]
        ax.plot(
            xs, ys, "D", color="#CC79A7", ms=6, mec="white", label="Autumn totals lethal (Martin 2001)"
        )
        ax.set(
            xscale="log",
            yscale="log",
            ylim=(2.5, 100),
            xlim=(min(c_values), max(c_values)),
            xlabel="Harm strength $c$",
            title=HARM_TITLES[coupling],
        )
        ax.tick_params(axis="x", which="minor", labelbottom=False)
    axes[0].set_yticks([3, 5, 11, 20, 50, 84], ["3", "5", "11", "20", "50", "84"])
    axes[0].set_ylabel("Late-October mites / 100 adults")
    axes[0].text(0.035, 12.3, "≤11 must survive", fontsize=7.5, color="#0072B2")
    axes[0].text(0.035, 22.5, "≥20 must not survive", fontsize=7.5, color="#D55E00")
    axes[0].text(0.035, 4, "survives\nthe winter", fontsize=8, color=".3")
    axes[0].text(0.3, 35, "falls below\n1,000 adults", fontsize=8, color=".3")
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="outside lower center",
        ncols=4,
        frameon=False,
        fontsize=8.5,
    )
    return fig


calibration = cache_result("calibration", RUN_HEAVY, run_calibration)
display(Markdown(calibration_table(calibration)))
show_figure(plot_calibration(calibration), "calibration")
