def dominant_mode(model, N, brood):
    """Leading eigenvalue of the frozen-N mite matrix and the phoretic share of its eigenvector."""
    values, vectors = np.linalg.eig(model.matrix(N, brood))
    k = np.argmax(values.real)
    v = abs(vectors[:, k].real)
    return float(values[k].real), float(v[0] / v.sum())


def adiabatic_log_growth(model, orbit, points=400):
    cuts = sorted({0.0, YEAR, *seasonal_cuts(model, 0, YEAR)})
    total = 0.0
    for a, b in zip(cuts[:-1], cuts[1:]):
        brood = model.brood((a + b) / 2)
        t = np.linspace(a, b, points)
        total += trapezoid([dominant_mode(model, orbit(x).sum(), brood)[0] for x in t], t)
    return float(total)


def adiabatic_study(efficacy=0.95, days=range(0, YEAR, 5), kills=np.linspace(0, 0.99, 12)):
    orbit = bee_orbit(BASE.bees)
    rows = []
    for length in LENGTHS:
        model = with_brood_length(BASE, length)
        flow = MiteFlow(model, orbit)
        growth = np.exp(adiabatic_log_growth(model, orbit))
        day_scan = [
            dict(
                day=day,
                phoretic_share=(share := dominant_mode(model, orbit(day).sum(), model.brood(day))[1]),
                adiabatic=float(growth * (1 - efficacy * share)),
                exact=rho(flow.monodromy(Policy("scan", (day,), efficacy))),
            )
            for day in days
        ]
        kill_scan = [
            dict(
                efficacy=float(k),
                adiabatic=float(growth * (1 - k)),
                exact=rho(flow.monodromy(Policy("scan", (20,), float(k)))),
            )
            for k in kills
        ]
        rows.append(
            dict(
                brood_days=length,
                brood_start=model.winter_end,
                brood_end=model.winter_start,
                untreated_adiabatic=float(growth),
                untreated_exact=rho(mite_monodromy(model, orbit)),
                day_scan=day_scan,
                kill_scan=kill_scan,
            )
        )
    for row in rows:
        for scan in (row["day_scan"], row["kill_scan"]):
            for r in scan:
                r["relative_error"] = r["adiabatic"] / r["exact"] - 1
        row["untreated_relative_error"] = row["untreated_adiabatic"] / row["untreated_exact"] - 1
    return dict(efficacy=efficacy, rows=rows)


def plot_adiabatic(study):
    fig, ax = plt.subplots(figsize=(8, 3.4), layout="constrained")
    clip = 60
    peaks = []
    for row, color in zip(study["rows"], ("#0072B2", "#E69F00", "#009E73")):
        days = np.array([r["day"] for r in row["day_scan"]])
        err = 100 * np.array([r["relative_error"] for r in row["day_scan"]])
        ax.plot(
            days,
            np.clip(err, -100, clip),
            color=color,
            lw=1.6,
            label=f"{row['brood_days']:g}-day brood season",
        )
        for edge in (row["brood_start"], row["brood_end"]):
            ax.axvline(edge, color=color, ls=":", lw=0.9)
        peaks.append((row["brood_days"], err.max(), color))
    ax.axhspan(-10, 10, color=".9", lw=0, zorder=0)
    ax.axhline(0, color=".4", lw=0.8)
    ax.text(150, 12, "within ±10%", fontsize=8, color=".35")
    ax.text(100, -95, "brood switches on (dotted)", fontsize=8, color=".35", ha="right")
    ax.text(255, -95, "switches off", fontsize=8, color=".35", ha="right")
    ax.text(
        150,
        52,
        "peaks above the axis: "
        + ", ".join(f"+{p:,.0f}% ({d:g} days)" for d, p, _ in peaks[::-1] if p > clip),
        fontsize=8,
        color=".25",
    )
    ax.set(
        xlim=(0, YEAR),
        ylim=(-100, clip + 2),
        xlabel="Day of a single 95% treatment",
        ylabel="Error of adiabatic multiplier (%)",
    )
    ax.legend(fontsize=8, loc="center left", frameon=False)
    show_figure(fig, "adiabatic")


adiabatic = adiabatic_study()
plot_adiabatic(adiabatic)
for row in adiabatic["rows"]:
    scan = row["day_scan"]
    good = [r for r in scan if abs(r["relative_error"]) <= 0.1]
    after_off = [((r["day"] - row["brood_end"]) % YEAR, r["relative_error"]) for r in scan]
    recovered = min(
        (
            lag
            for lag, err in after_off
            if lag > 0
            and abs(err) <= 0.1
            and all(abs(e) <= 0.1 for l, e in after_off if lag <= l < YEAR - row["brood_days"])
        ),
        default=None,
    )
    row["days_after_switch_off_until_within_10pct"] = recovered
    print(
        f"{row['brood_days']:g} days: untreated ρ_ad {row['untreated_adiabatic']:.2f} vs ρ {row['untreated_exact']:.2f} "
        f"({row['untreated_relative_error']:+.1%}); day-20 kill scan max |error| "
        f"{max(abs(r['relative_error']) for r in row['kill_scan']):.1%}; pulse days within 10%: {len(good)}/{len(scan)}; "
        f"worst over/under {max(r['relative_error'] for r in scan):+.0%} / {min(r['relative_error'] for r in scan):+.0%}; "
        f"after brood switch-off the error stays beyond 10% for {recovered} days"
    )
