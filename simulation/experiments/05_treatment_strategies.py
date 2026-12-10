# Finite-load trajectories and summaries


def legacy_policies(efficacy):
    return [
        named_policy("untreated", 0.0),
        named_policy("soft", efficacy, day=180),
        named_policy("harsh", efficacy, day=180, loss=0.05),
        *(named_policy(name, efficacy) for name in ("winter", "late_aug", "split", "adaptive")),
    ]


def wilson(count, n):
    z = 1.959963984540054
    p = count / n
    centre = p + z * z / (2 * n)
    radius = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [
        max(0.0, (centre - radius) / (1 + z * z / n)),
        min(1.0, (centre + radius) / (1 + z * z / n)),
    ]


def summarise(rows):
    n = len(rows)
    counts = {label: sum(r["dip_classification"] == label for r in rows) for label in OUTCOMES}
    times = [r["time_to_collapse"] for r in rows if r["time_to_collapse"] is not None]
    dip = sum(r["primary_dip"] for r in rows)
    dead = [r for r in rows if r["below_100_day"] is not None]
    lags = [r["collapse_day"] - r["below_100_day"] for r in dead if r["collapse_day"] is not None]
    exposure = sum(r["followup_years"] for r in rows)
    return dict(
        n=n,
        outcomes=counts,
        collapse_fraction=len(times) / n,
        collapse_ci=wilson(len(times), n),
        dip_count=dip,
        dip_fraction=dip / n,
        dip_ci=wilson(dip, n),
        collapse_quartiles_days=np.quantile(times, [0.25, 0.5, 0.75]).tolist() if times else None,
        collapsed_by_year={year: sum(t <= year * YEAR for t in times) / n for year in (1, 2, 5, 10)},
        below_100=len(dead),
        below_100_without_collapse=len(dead) - len(lags),
        collapse_without_below_100=len(times) - len(lags),
        median_100_to_1_days=float(np.median(lags)) if lags else None,
        pulses_per_year=sum(r["actions"] for r in rows) / exposure,
        loss_per_year=sum(r["adult_loss"] for r in rows) / exposure,
    )


# Finite-load explorer
def finite_explorer(policy, efficacy, load, size, introduction_day, trigger, cap, loss):
    model = with_brood_length(BASE, 183)
    intervention = named_policy(
        policy,
        efficacy if policy != "untreated" else 0.0,
        day=180 if policy in ("harsh", "soft") else None,
        trigger=trigger,
        max_pulses_per_year=np.inf if cap is None else cap,
        loss=loss if policy != "untreated" else 0.0,
    )
    run, result = finite_run(model, intervention, load, size, introduction_day, sample=3.0)
    fig, (adults, mites) = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
    t = run["t"] - introduction_day
    color = POLICY_COLORS[policy]
    adults.plot(t, run["y"][:2].sum(0), color=color)
    adults.axhline(1000, color=".45", ls=":", label="1,000 adults")
    for action in run["actions"]:
        adults.plot(action["day"] - introduction_day, sum(action["after"][:2]), "|", color=color, ms=9)
    mites.plot(t, np.maximum(run["y"][2], 0.01), color=color, label="Phoretic")
    mites.plot(t, np.maximum(run["y"][3], 0.01), "--", color=color, label="In brood")
    adults.set(
        ylabel="Adults (bees)",
        title=f"{policy.title()} · {result['dip_classification'].replace('_', ' ')}",
    )
    mites.set(
        xlabel="Days since introduction", ylabel="Mites (count)", yscale="log", xlim=(0, YEARS * YEAR)
    )
    mites.legend()
    return fig


# Follow the adult and mite populations for ten years.
if SHOW_WIDGETS and widgets is not None:
    widget_panel(
        finite_explorer,
        dict(
            policy=widgets.Dropdown(
                options=["adaptive", "untreated", "winter", "soft", "harsh", "late_aug", "split"],
                description="Policy",
            ),
            efficacy=slider(0, 1, 0.01, 0.99, "Kill fraction"),
            load=slider(0.01, 40, 0.01, 0.5, "Mites/100"),
            size=slider(0.25, 1.5, 0.05, 1.0, "Starting size"),
            introduction_day=slider(0, 364, 1, 125, "Intro day", integer=True),
            trigger=slider(1, 4, 1, 3, "Trigger", integer=True),
            cap=widgets.Dropdown(
                options=[("Uncapped", None), ("1", 1), ("2", 2), ("3", 3)], description="Annual cap"
            ),
            loss=widgets.Dropdown(
                options=[("0%", 0.0), ("1%", 0.01), ("2%", 0.02), ("5%", 0.05)],
                description="Adult loss",
            ),
        ),
    )


show_figure(finite_explorer("adaptive", 0.99, 0.5, 1.0, 125, 3, None, 0.0), "finite_explorer")


# Counterexample: local suppression without protection
def counterexample(efficacy=0.99, load=0.5, years=2):
    model = with_brood_length(BASE, 183)
    winter = named_policy("winter", efficacy)
    trigger = named_policy("adaptive", efficacy)
    winter_rho = rho(mite_monodromy(model, bee_orbit(model.bees), winter))
    fig, (adults, mites) = plt.subplots(
        2,
        1,
        figsize=(9, 5.2),
        sharex=True,
        layout="constrained",
        gridspec_kw=dict(height_ratios=[1.25, 1]),
    )
    out = {}
    for policy, color, label in (
        (winter, "#0072B2", f"Winter treatment on day 20 ($\\rho$ = {winter_rho:.2f})"),
        (
            trigger,
            "#009E73",
            "Monitor and treat (sample every 28 days,\ntreat above 3 mites per 100 adults)",
        ),
    ):
        run, result = finite_run(model, policy, load, years=years, sample=1.0)
        t = run["t"]
        n = run["y"][:2].sum(0)
        adults.plot(t, n, color=color, lw=1.8, label=label)
        mites.semilogy(t, np.maximum(infestation(run["y"]), 1e-2), color=color, lw=1.6)
        for action in run["actions"]:
            adults.plot(action["day"], sum(action["after"][:2]), "v", color=color, ms=6)
            mites.plot(action["day"], max(infestation(action["after"]), 1e-2), "v", color=color, ms=6)
        out[policy.name] = result
        if policy.name == "winter":
            out["winter_cross"] = float(t[np.argmax(n < 1000)])
    w = out["winter"]
    adults.axhline(1000, color=".4", ls=":", lw=1)
    adults.text(INTRO + 3, 2200, "1,000 adults: dip threshold", fontsize=8, color=".35")
    below = out["winter_cross"]
    adults.annotate(
        f"winter-treatment colony below 1,000\nadults from day {below:.0f}",
        (below, 1000),
        (395, 24000),
        fontsize=8.5,
        color="#0072B2",
        arrowprops=dict(arrowstyle="->", color="#0072B2"),
    )
    adults.axvline(YEAR + 20, color="#0072B2", ls="--", lw=1)
    adults.text(
        YEAR + 26, 52000, "first scheduled\nwinter treatment\n(day 385)", fontsize=8, color="#0072B2"
    )
    for k in range(years + 1):
        start, end = k * YEAR + model.winter_end, k * YEAR + model.winter_start
        for ax in (adults, mites):
            ax.axvspan(start, end, color="#E69F00", alpha=0.08, lw=0)
    mites.axhline(3, color="#009E73", ls=":", lw=1)
    mites.text(690, 4.2, "treatment threshold: 3 mites / 100 adults", fontsize=8, color="#009E73")
    adults.set(
        ylabel="Adults",
        ylim=(0, 70000),
        title="Same colony, same 99% kill, mites introduced on day 125",
    )
    adults.yaxis.set_major_formatter(THOUSANDS)
    adults.legend(fontsize=8, loc="upper right", frameon=False)
    mites.set(
        ylabel="Phoretic mites / 100 adults",
        xlabel="Calendar day (shading: brood season)",
        xlim=(INTRO, INTRO + years * YEAR),
        ylim=(1e-2, 1e3),
    )
    return fig, out


fig, counter = counterexample()
show_figure(fig, "counterexample")
print(
    f"Winter pulse: below 1,000 adults from day {counter['winter_cross']:.0f}, primary dip on day "
    f"{counter['winter']['operational_failure']:.0f}, first scheduled pulse on day {YEAR + 20}; "
    f"triggered rule: {counter['adaptive']['actions']} pulses, dip {counter['adaptive']['primary_dip']}"
)


# Animated policy comparison


def animation_scenario():
    model = with_brood_length(BASE, 183)
    names = ("untreated", "winter", "harsh", "adaptive")
    policies = [
        named_policy(
            name,
            0.0 if name == "untreated" else 0.99,
            day=180 if name == "harsh" else None,
            loss=0.05 if name == "harsh" else 0.0,
            min_spacing_days=0.0 if name == "adaptive" else 28.0,
        )
        for name in names
    ]
    traces = {p.name: finite_run(model, p, 0.5, sample=1.0) for p in policies}
    capped = named_policy("adaptive", 0.99, max_pulses_per_year=2)
    candidate = finite_run(model, capped, 0.5, sample=1.0)
    cutoff = INTRO + 3 * YEAR
    pulses = lambda run: [a["day"] for a in run["actions"] if a["day"] <= cutoff]
    if pulses(traces["adaptive"][0]) != pulses(candidate[0]):
        traces["adaptive K=2"] = candidate
    winter_rho = rho(mite_monodromy(model, policy=policies[1]))
    return model, traces, winter_rho


ANIMATION_LABELS = {**POLICY_LABELS, "adaptive K=2": "Monitor and treat, at most 2 a year"}


def animation_axes(model, traces):
    fig = plt.figure(figsize=(12, 6.2), layout="constrained")
    gs = fig.add_gridspec(2, 2, width_ratios=[3.3, 1.35])
    adults = fig.add_subplot(gs[0, 0])
    mites = fig.add_subplot(gs[1, 0], sharex=adults)
    side = fig.add_subplot(gs[:, 1])
    side.axis("off")
    cutoff = INTRO + 3 * YEAR
    for ax in (adults, mites):
        for year in range(4):
            ax.axvspan(
                model.winter_end + YEAR * year,
                model.winter_start + YEAR * year,
                color="#E69F00",
                alpha=0.13,
            )
        ax.set_xlim(INTRO, cutoff)
    peak = max(run["y"][:2, run["t"] <= cutoff].sum(0).max() for run, _ in traces.values())
    adults.set(ylabel="Adult bees", ylim=(0, peak * 1.06))
    adults.axhline(1000, color=".35", lw=0.8, ls=":")
    adults.text(INTRO + 12, 3400, "1,000 adults", fontsize=8, color=".35")
    mites.set(yscale="log", ylabel="Mites", xlabel="Calendar day", ylim=(0.03, 1e5))
    side.text(0.02, 0.95, "At this day", weight="bold", fontsize=12, transform=side.transAxes)
    side.text(
        0.02,
        0.035,
        "Solid  mites on adults\nDashed  mites in brood\nShading  brood season",
        fontsize=8,
        transform=side.transAxes,
    )
    artists = {}
    for i, name in enumerate(traces):
        color = POLICY_COLORS[name.split()[0]] if " " not in name else "#CC79A7"
        (line,) = adults.plot([], [], color=color, lw=2)
        (vp,) = mites.plot([], [], color=color, lw=1.6)
        (vr,) = mites.plot([], [], "--", color=color, lw=1.4)
        (pulse,) = adults.plot([], [], "o", color=color, mfc="white", ms=6, mew=1.6)
        side.text(
            0.02,
            0.85 - i * 0.145,
            ANIMATION_LABELS[name],
            color=color,
            weight="bold",
            fontsize=10,
            transform=side.transAxes,
        )
        status = side.text(
            0.02, 0.812 - i * 0.145, "", fontsize=8.5, va="top", transform=side.transAxes
        )
        artists[name] = (line, vp, vr, pulse, status)
    cursor = [ax.axvline(INTRO, color=".5", lw=0.6) for ax in (adults, mites)]
    title = fig.suptitle("", fontsize=11)
    return fig, artists, cursor, title


def animation_frame(day, traces, artists, cursor, title, winter_rho):
    for guide in cursor:
        guide.set_xdata([day, day])
    for name, (run, result) in traces.items():
        line, vp, vr, pulse, status = artists[name]
        idx = np.searchsorted(run["t"], day, side="right")
        states = run["y"][:, :idx]
        time = run["t"][:idx]
        line.set_data(time, states[:2].sum(0))
        vp.set_data(time, np.where(states[2] > 0.03, states[2], np.nan))
        vr.set_data(time, np.where(states[3] > 0.03, states[3], np.nan))
        past = [a for a in run["actions"] if a["day"] <= day]
        recent = [a for a in past if day - a["day"] < 20]
        pulse.set_data([a["day"] for a in recent], [sum(a["after"][:2]) for a in recent])
        alive = lambda when: when is not None and when <= day
        label = (
            "collapsed"
            if alive(result["collapse_day"])
            else "recovered"
            if alive(result["recovery_confirmed"])
            else "dip"
            if alive(result["operational_failure"])
            else "no confirmed dip"
        )
        state = run["y"][:, max(idx - 1, 0)]
        load = f"{infestation(state):.2f} mites / 100" if label != "collapsed" else "— mites / 100"
        status.set_text(
            f"Day {day:.0f} · {sum(state[:2]):,.0f} adults\n{load} · {len(past)} treatments\n{label}"
        )
    winter = traces["winter"][1]
    adaptive = traces["adaptive"][1]
    hit, trigger = winter["operational_failure"], adaptive["first_pulse"]
    if day < hit:
        caption = f"Winter treatment: yearly multiplier {winter_rho:.2f} < 1, so rare mites decline."
    elif day < hit + 180:
        caption = f"By day {hit:.0f} the winter-treatment colony has spent 14 days below 1,000 adults. Its first treatment is on day 385."
    else:
        caption = f"Monitor and treat (no limit) first treats on day {trigger:.0f}. Ten-year outcome: {adaptive['dip_classification'].replace('_', ' ')}."
    title.set_text(caption)


def save_comparison_animation(path, model, traces, winter_rho):
    fig, artists, cursor, title = animation_axes(model, traces)
    times = np.linspace(INTRO, INTRO + 3 * YEAR, 320)
    movie = FuncAnimation(
        fig,
        animation_frame,
        frames=times,
        fargs=(traces, artists, cursor, title, winter_rho),
        cache_frame_data=False,
    )
    for dpi in (105, 90, 75):
        movie.save(path, writer=PillowWriter(fps=20), dpi=dpi)
        if path.stat().st_size <= 8_000_000:
            break
    if path.stat().st_size > 8_000_000:
        raise RuntimeError(f"Comparison GIF exceeds 8 MB: {path.stat().st_size}")
    if writers.is_available("ffmpeg"):
        movie.save(path.with_suffix(".mp4"), writer="ffmpeg", fps=20, dpi=112)
    plt.close(fig)


animation_model, animation_traces, winter_rho = animation_scenario()


animation_summary = {name: result for name, (_, result) in animation_traces.items()}


animation_summary["winter_multiplier"] = winter_rho


animation_summary["winter_first_scheduled_pulse"] = named_policy("winter", 0.99).pulses(
    INTRO, INTRO + YEAR
)[0][0]


animation_path = ROOT / "outputs" / "figures" / "policy_comparison.gif"


if RUN_HEAVY == "full" or not animation_path.is_file():
    animation_path.parent.mkdir(parents=True, exist_ok=True)
    save_comparison_animation(animation_path, animation_model, animation_traces, winter_rho)


print(
    {
        name: row["dip_classification"]
        for name, row in animation_summary.items()
        if isinstance(row, dict)
    }
)


# A still frame of the animation for the printed report
from PIL import Image as PILImage

with PILImage.open(animation_path) as gif:
    gif.seek(gif.n_frames - 1)
    gif.convert("RGB").save(FIGURES / "policy_comparison_still.png")
print(f"Saved the last of {gif.n_frames} animation frames as policy_comparison_still.png")


# Paired design, matched budgets and factorial sweep


INTRO_DAYS = (35, 125, 200, 280)


def draws(n, seed=SEED):
    unit = qmc.LatinHypercube(d=5, seed=seed).random(n)
    return [
        dict(
            sample=i,
            harm=float(harm),
            period=float(4 + 7 * residence),
            offset=float(-0.05 + 0.1 * efficacy),
            brood=float(128 + 55 * brood),
            load=float(0.5 + 39.5 * load),
        )
        for i, (harm, residence, efficacy, brood, load) in enumerate(unit)
    ]


def draw_model(draw):
    growth = fitted_growth(BASE.reference_N, draw["period"])
    model = BASE.with_(invasion=growth["invasion"], offspring=growth["offspring"])
    return with_brood_length(model, draw["brood"])


def best_fixed_days(size="full"):
    """Minimise the mean annual multiplier over the three reference brood lengths."""
    flows = [MiteFlow(with_brood_length(BASE, days), bee_orbit(BASE.bees)) for days in LENGTHS]
    days = list(range(YEAR)) if size == "full" else sorted({20, 105, *range(0, YEAR, 14)})
    schedules = [[(day,) for day in days], [tuple(sorted((20, day))) for day in days if day != 20]]
    return {
        budget: min(
            candidates,
            key=lambda days: (
                np.mean([rho(flow.monodromy(Policy("fixed", days, 0.95))) for flow in flows]),
                sum(abs(day - 20) for day in days),
            ),
        )
        for budget, candidates in enumerate(schedules, 1)
    }


def adaptive_spec(cap, loss, interval=28, trigger=3, spacing=28):
    name = f"A{cap if cap is not None else '∞'}/{100 * loss:g}%"
    return dict(
        label=name,
        name="adaptive",
        cap=cap,
        loss=loss,
        interval=interval,
        trigger=trigger,
        spacing=spacing,
    )


def comparison_specs(fixed):
    specs = [adaptive_spec(cap, loss) for cap, loss in product((1, 2, None), (0.0, 0.02))]
    for cap, loss in product((1, 2), (0.0, 0.02)):
        specs.append(dict(label=f"F{cap}/{100 * loss:g}%", name="fixed", loss=loss, days=fixed[cap]))
    return specs + [dict(adaptive_spec(None, 0.0, spacing=0), label="Original adaptive")]


def resolve_policy(spec, efficacy):
    name = spec["name"]
    if name == "fixed":
        return Policy(name, tuple(spec["days"]), efficacy, loss=spec["loss"])
    if name == "adaptive":
        return named_policy(
            name,
            efficacy,
            trigger=spec["trigger"],
            loss=spec["loss"],
            max_pulses_per_year=np.inf if spec["cap"] is None else spec["cap"],
            min_spacing_days=spec["spacing"],
            sampling_interval=spec["interval"],
        )
    return named_policy(
        name, 0.0 if name == "untreated" else efficacy, day=spec.get("day"), loss=spec.get("loss", 0.0)
    )


def original_specs():
    return [
        dict(label=name, name=name, day=day, loss=loss)
        for name, day, loss in (
            ("untreated", None, 0.0),
            ("soft", 180, 0.0),
            ("harsh", 180, 0.05),
            ("winter", 20, 0.0),
            ("late_aug", 235, 0.0),
            ("split", None, 0.0),
        )
    ] + [dict(adaptive_spec(None, 0.0, spacing=0), label="adaptive")]


def policy_draw(draw, specs, phases, sensitivity=False):
    model = draw_model(draw)
    efficacy = float(np.clip(0.95 + draw["offset"], 0, 1))
    policies = [(spec["label"], resolve_policy(spec, efficacy)) for spec in specs]
    rows = []
    for phase, (coupling, (lo, hi)) in product(phases, COUPLINGS.items()):
        scenario = model.with_(coupling=coupling, c=lo + draw["harm"] * (hi - lo))
        initial = initial_state(bee_orbit(model.bees)(phase), draw["load"], model, model.brood(phase))
        for label, policy in policies:
            _, result = finite_run(
                scenario, policy, draw["load"], phase=phase, initial=initial, sensitivity=sensitivity
            )
            rows.append(
                dict(sample=draw["sample"], coupling=coupling, phase=phase, policy=label, **result)
            )
    return rows


def collect_draws(sample, specs, phases, *, sensitivity=False):
    if N_WORKERS == 1:
        batches = [policy_draw(draw, specs, phases, sensitivity) for draw in sample]
    else:
        batches = Parallel(n_jobs=N_WORKERS, backend="loky", verbose=10)(
            delayed(policy_draw)(draw, specs, phases, sensitivity) for draw in sample
        )
    return [row for batch in batches for row in batch]


def summaries(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["phase"], row["coupling"], row["policy"]].append(row)
    return [
        dict(phase=phase, coupling=coupling, policy=policy, **summarise(group))
        for (phase, coupling, policy), group in groups.items()
    ]


def matched_effects(rows, specs, fixed_prefix="F"):
    pairs = []
    by_key = {(r["phase"], r["coupling"], r["policy"], r["sample"]): r for r in rows}
    for phase, coupling, cap, loss in product(
        sorted({r["phase"] for r in rows}), COUPLINGS, (1, 2), (0, 2)
    ):
        adaptive, fixed = f"A{cap}/{loss}%", f"{fixed_prefix}{cap}/{loss}%"
        sample = [
            r for r in rows if (r["phase"], r["coupling"], r["policy"]) == (phase, coupling, adaptive)
        ]
        metrics = {}
        for key in ("primary_dip", "collapsed"):
            changes = []
            for row in sample:
                other = by_key[phase, coupling, fixed, row["sample"]]
                value = lambda r: r["collapse_day"] is not None if key == "collapsed" else r[key]
                changes.append(int(value(row)) - int(value(other)))
            metrics[key] = dict(
                adaptive_only=changes.count(1),
                fixed_only=changes.count(-1),
                adaptive_minus_fixed=float(np.mean(changes)),
            )
        pairs.append(dict(phase=phase, coupling=coupling, adaptive=adaptive, fixed=fixed, **metrics))
    return pairs


def run_matched(size):
    n = 256 if size == "full" else 4
    fixed = best_fixed_days(size)
    sample, specs = draws(n), comparison_specs(fixed)
    rows = collect_draws(sample, specs, (INTRO,))
    return dict(
        draw_seed=SEED,
        draws=sample,
        specs=specs,
        fixed_days=fixed,
        rows=rows,
        summary=summaries(rows),
        paired=matched_effects(rows, specs),
    )


def run_ensemble(size):
    sample = sensitivity_draws(size)
    specs = original_specs()
    rows = collect_draws(sample, specs, (INTRO,), sensitivity=True)
    return dict(
        draw_seed=SEED,
        source_draw_count=256,
        draws=sample,
        specs=specs,
        rows=rows,
        summary=summaries(rows),
    )


def sensitivity_draws(size):
    sample = sorted(draws(256), key=lambda draw: draw["brood"])[1::4]
    return sample if size == "full" else sample[::16]


# Fixed schedules chosen for finite-load protection


TRAINING_SEED = SEED + 1


def fixed_spec(label, days, loss):
    return dict(label=label, name="fixed", loss=loss, days=tuple(sorted(int(day) for day in days)))


def protection_score(rows):
    """Mean of the collapse and primary-dip fractions, pooled over couplings and draws."""
    collapses = sum(row["collapse_day"] is not None for row in rows)
    dips = sum(row["primary_dip"] for row in rows)
    return dict(score=(collapses + dips) / (2 * len(rows)), collapses=collapses, dips=dips, n=len(rows))


def score_schedules(sample, schedules):
    specs = [fixed_spec(str(days), days, 0.0) for days in schedules]
    groups = defaultdict(list)
    for row in collect_draws(sample, specs, (INTRO,)):
        groups[row["policy"]].append(row)
    return [dict(days=list(spec["days"]), **protection_score(groups[spec["label"]])) for spec in specs]


def search_protection_days(size):
    """Grid search on training draws that are separate from the evaluation draws."""
    full = size == "full"
    sample = draws(64 if full else 2, seed=TRAINING_SEED)
    single_step, pair_step = (7, 28) if full else (56, 112)
    singles = [(day,) for day in range(0, YEAR, single_step)]
    pairs = list(combinations(range(0, YEAR, pair_step), 2))
    scored = score_schedules(sample, singles + pairs)
    rank = lambda row: (row["score"], row["dips"], row["days"])
    if full:
        # Local refinement around the coarse optima.
        seen = {tuple(row["days"]) for row in scored}
        one = min((row for row in scored if len(row["days"]) == 1), key=rank)["days"][0]
        two = min((row for row in scored if len(row["days"]) == 2), key=rank)["days"]
        local = {((one + step) % YEAR,) for step in range(-6, 7)}
        local |= {
            tuple(sorted(((two[0] + i) % YEAR, (two[1] + j) % YEAR)))
            for i, j in product((-14, -7, 0, 7, 14), repeat=2)
        }
        local = sorted(days for days in local if len(set(days)) == len(days) and days not in seen)
        scored += score_schedules(sample, local)
    best = {
        budget: min((row for row in scored if len(row["days"]) == budget), key=rank)["days"]
        for budget in (1, 2)
    }
    return dict(training_seed=TRAINING_SEED, training_draws=sample, candidates=scored, best=best)


def protection_specs(days):
    return [
        fixed_spec(f"L{budget}/{100 * loss:g}%", days[budget], loss)
        for budget, loss in product((1, 2), (0.0, 0.02))
    ]


def run_finite_fixed(size):
    full = size == "full"
    search = search_protection_days(size)
    days = {int(budget): value for budget, value in search["best"].items()}
    specs = protection_specs(days)
    matched_sample, intro_sample = draws(256 if full else 4), draws(64 if full else 4)
    matched_rows = collect_draws(matched_sample, specs, (INTRO,))
    intro_rows = collect_draws(intro_sample, specs, INTRO_DAYS)
    return dict(
        draw_seed=SEED,
        protection_days=days,
        specs=specs,
        search=search,
        matched_rows=matched_rows,
        matched_summary=summaries(matched_rows),
        introduction_rows=intro_rows,
        introduction_summary=summaries(intro_rows),
    )


# Ensemble summaries and policy trade-offs


def outcome_table(rows):
    lines = [
        "| Coupling | Policy | Collapsed / n | Median [IQR], days | By years 1 / 2 / 5 / 10 | <100 only | Pulses/year | Adults lost/year |",
        "|---|---|---:|---:|---|---:|---:|---:|",
    ]
    for row in rows:
        times = row["collapse_quartiles_days"]
        summary = f"{times[1]:.0f} [{times[0]:.0f}–{times[2]:.0f}]" if times else "—"
        fractions = " / ".join(f"{v:.0%}" for v in row["collapsed_by_year"].values())
        lines.append(
            f"| {row['coupling'].replace('_', ' ')} | {row['policy']} | "
            f"{row['outcomes']['collapsed']} / {row['n']} | {summary} | {fractions} | "
            f"{row['below_100_without_collapse']} | {row['pulses_per_year']:.2f} | {row['loss_per_year']:.0f} |"
        )
    display(Markdown("\n".join(lines)))


import textwrap


def plot_ensemble(result):
    fig, axes = plt.subplots(3, 1, figsize=(9, 7.5), sharex=True, layout="constrained")
    names = [p["label"] for p in result["specs"]]
    for coupling, ax in zip(COUPLINGS, axes):
        group = {r["policy"]: r for r in result["summary"] if r["coupling"] == coupling}
        total = np.zeros(len(names))
        for label, color in zip(OUTCOMES, OUTCOME_COLORS):
            fraction = np.array([group[name]["outcomes"][label] / group[name]["n"] for name in names])
            ax.bar(range(len(names)), fraction, bottom=total, color=color, label=OUTCOME_LABELS[label])
            total += fraction
        ax.set(title=HARM_TITLES[coupling], ylabel="Fraction of draws")
    axes[-1].set_xticks(
        range(len(names)), [textwrap.fill(POLICY_LABELS.get(n, n), 14) for n in names], fontsize=8
    )
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=4, fontsize=8)
    show_figure(fig, "ensemble")


def pareto_mask(group):
    columns = ("pulses_per_year", "loss_per_year", "collapse_fraction", "dip_fraction")
    metrics = np.asarray([[row[c] for c in columns] for row in group])
    return [
        not np.any(np.all(metrics <= point, axis=1) & np.any(metrics < point, axis=1))
        for point in metrics
    ]


POLICY_FAMILIES = {
    "A1": ("Adaptive, at most 1 pulse/yr", "#009E73", "o"),
    "A2": ("Adaptive, at most 2 pulses/yr", "#009E73", "^"),
    "A∞": ("Adaptive, uncapped", "#009E73", "D"),
    "Original adaptive": ("Adaptive, original (no spacing)", "#009E73", "*"),
    "F1": ("Fixed for invasion, 1 pulse/yr", "#0072B2", "s"),
    "F2": ("Fixed for invasion, 2 pulses/yr", "#0072B2", "v"),
    "L1": ("Fixed for protection, 1 pulse/yr", "#D55E00", "s"),
    "L2": ("Fixed for protection, 2 pulses/yr", "#D55E00", "v"),
}


def policy_family(name):
    return POLICY_FAMILIES[name if name in POLICY_FAMILIES else name.split("/")[0]]


FAMILIES = (
    ("Triggered (3/100, 28-day checks)", "triggered", ("A1/2%", "A2/2%", "A∞/2%"), ("1", "2", "∞")),
    ("Suppression-optimised dates", "suppression", ("F1/2%", "F2/2%"), ("1", "2")),
    ("Protection-optimised dates", "protection", ("L1/2%", "L2/2%"), ("1", "2")),
)


def plot_matched(matched, protection):
    rows = {
        (r["coupling"], r["policy"]): r for r in [*matched["summary"], *protection["matched_summary"]]
    }
    fig, axes = plt.subplots(2, 3, figsize=(11, 5.6), sharex=True, sharey=True, layout="constrained")
    for col, coupling in enumerate(COUPLINGS):
        for row, metric in enumerate(("collapse", "dip")):
            ax = axes[row, col]
            for label, family, names, budgets in FAMILIES:
                pts = [rows[coupling, n] for n in names]
                x = [p["pulses_per_year"] for p in pts]
                y = [p[f"{metric}_fraction"] for p in pts]
                color = FAMILY_COLORS[family]
                ax.plot(x, y, "-", color=color, lw=1.3, alpha=0.6)
                ax.scatter(
                    x,
                    y,
                    s=70,
                    color=color,
                    zorder=3,
                    edgecolor="white",
                    linewidth=0.8,
                    label=label if row == col == 0 else None,
                )
                for xi, yi, b in zip(x, y, budgets):
                    ax.text(
                        xi,
                        yi,
                        b,
                        ha="center",
                        va="center",
                        fontsize=7,
                        color="white",
                        zorder=4,
                        fontweight="bold",
                    )
            ax.set(ylim=(-0.06, 1.08), xlim=(-0.15, 4.1))
            if row == 0:
                ax.set_title(HARM_TITLES[coupling])
            if row == 1:
                ax.set_xlabel("Pulses per colony-year")
        axes[0, 0].set_ylabel("Fraction collapsed")
        axes[1, 0].set_ylabel("Fraction with a dip")
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        loc="outside lower center",
        ncols=3,
        frameon=False,
        fontsize=8.5,
        title="Numbers in markers: pulses allowed per year (∞ = uncapped)",
        title_fontsize=8,
    )
    show_figure(fig, "matched_budget")


def calendar_dates(*experiments):
    """Look up the actual treatment dates recorded for each fixed strategy."""
    return {
        spec["label"]: spec["days"]
        for experiment in experiments
        for spec in experiment["specs"]
        if spec["name"] == "fixed"
    }


def protection_comparison(matched, protection):
    """Collapse and dip counts at 2% adult cost for adaptive, invasion-fixed and protection-fixed arms."""
    summary = {
        (r["coupling"], r["policy"]): r for r in [*matched["summary"], *protection["matched_summary"]]
    }
    order = ["A1/2%", "F1/2%", "L1/2%", "A2/2%", "F2/2%", "L2/2%", "A∞/2%"]
    lines = [
        "| Policy | Days | "
        + " | ".join(f"{k.replace('_', ' ')} collapse / dip" for k in COUPLINGS)
        + " | Treatments/colony-year (mass laws) | Inspections/yr |",
        "|---|---|" + "---:|" * (len(COUPLINGS) + 2),
    ]
    days = calendar_dates(matched, protection)
    for name in order:
        rows = [summary[k, name] for k in COUPLINGS]
        when = ", ".join(map(str, days[name])) if name in days else "28-day checks"
        effort = np.mean(
            [summary[law, name]["pulses_per_year"] for law in ("mass_phoretic", "mass_action")]
        )
        visits = 0 if name in days else len(range(0, YEAR, 28))
        lines.append(
            f"| {policy_family(name)[0]} | {when} | "
            + " | ".join(f"{r['outcomes']['collapsed']} / {r['dip_count']}" for r in rows)
            + f" | {effort:.2f} | {visits} |"
        )
    rows = [*matched["rows"], *protection["matched_rows"]]
    paired = matched_effects(rows, None, fixed_prefix="L")
    notes = [
        f"{p['coupling']} {p['adaptive']} vs {p['fixed']}: collapse adaptive-only {p['collapsed']['adaptive_only']}, "
        f"fixed-only {p['collapsed']['fixed_only']}"
        for p in paired
        if p["adaptive"].endswith("2%")
    ]
    n = summary["ratio", "A1/2%"]["n"]
    return (
        "\n".join(lines) + f"\n\nCounts out of {n} paired draws at 2% adult cost. Inspections are "
        "calendar samples of 100·V_P/N per year; fixed schedules need none.\n\n" + "  \n".join(notes)
    )


ensemble = cache_result("ensemble", RUN_HEAVY, run_ensemble)
plot_ensemble(ensemble)
outcome_table(ensemble["summary"])


matched = cache_result("matched", RUN_HEAVY, run_matched)
protection = cache_result("finite_fixed", RUN_HEAVY, run_finite_fixed)
plot_matched(matched, protection)
display(Markdown(protection_comparison(matched, protection)))
print(
    "Invasion-optimised fixed days:",
    matched["fixed_days"],
    "· protection-optimised fixed days:",
    protection["protection_days"],
)


# Learned treatment policy: batch Q-learning on the finite-load model (independent of RUN_HEAVY)


RUN_EXTENSIONS = os.environ.get("BEE_RUN_EXTENSIONS", "cached")  # cached | small | full
if RUN_EXTENSIONS not in {"cached", "small", "full"}:
    raise ValueError("BEE_RUN_EXTENSIONS must be cached, small or full")


def extension_cache(name, size, settings, run):
    """Load a full-size extension result whose settings match, or compute it (and save in full mode)."""
    path = CACHE / f"{name}.json"
    settings = json.loads(json.dumps(settings))
    if size == "cached":
        result = json.loads(path.read_text(encoding="utf-8"))
        if result.get("settings") != settings or result.get("size") != "full":
            raise RuntimeError(
                f"{path.name} does not match these settings; set BEE_RUN_EXTENSIONS=full"
            )
        return result
    started = perf_counter()
    result = run(size)
    result.update(
        settings=settings,
        size=size,
        execution=dict(
            seconds=perf_counter() - started,
            workers=N_WORKERS,
            machine=platform.platform(),
            date=datetime.now(timezone.utc).isoformat(),
            python=platform.python_version(),
            packages={p: metadata.version(p) for p in ("numpy", "scipy", "joblib")},
        ),
    )
    if size == "full":
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(result, allow_nan=False, separators=(",", ":")), encoding="utf-8")
        temp.replace(path)
    return result


RL = dict(
    decision_days=list(range(0, YEAR, 28)),  # the triggered policy's sampling calendar
    spacing=28.0,  # same minimum spacing as the triggered policy
    load_edges=[0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 8.0],
    size_edges=[5000.0, 15000.0, 30000.0],
    discount=0.97,  # per 28-day decision step
    pulse_cost=0.1,  # in units of a full 28-day step below 1,000 adults
    loss=0.02,  # adult loss per pulse, as in the paired policy comparison
    train_seed=SEED + 2,  # training draws are separate from the test draws
    train_draws=64,
    sizes=dict(
        small=dict(rounds=4, episodes=24, test_draws=12),
        full=dict(rounds=60, episodes=96, test_draws=256),
    ),
)
RL_SLOTS = len(RL["decision_days"])
RL_LOADS, RL_SIZES = len(RL["load_edges"]) + 1, len(RL["size_edges"]) + 1
RL_STATES = RL_SLOTS * RL_LOADS * RL_SIZES


def rl_state(day, y):
    """Observable state: sampling slot of the year, measured phoretic load band, adult-count band."""
    slot = min(int((day % YEAR) // 28), RL_SLOTS - 1)
    load = int(np.searchsorted(RL["load_edges"], infestation(y), side="right"))
    size = int(np.searchsorted(RL["size_edges"], y[0] + y[1], side="right"))
    return (slot * RL_LOADS + load) * RL_SIZES + size


def draw_scenario(draw, coupling):
    model = draw_model(draw)
    lo, hi = COUPLINGS[coupling]
    return model, model.with_(coupling=coupling, c=lo + draw["harm"] * (hi - lo))


def decision_run(scenario, initial, decide, efficacy, loss, phase=INTRO, years=YEARS):
    """Ten-year finite-load run in which decide(day, y) chooses to pulse at each sampling day."""
    end = phase + years * YEAR
    samples = sorted(
        YEAR * year + day
        for year in range(int(phase // YEAR), int(end // YEAR) + 1)
        for day in RL["decision_days"]
        if phase <= YEAR * year + day < end
    )
    sample_set, last, log = set(samples), [-np.inf], []

    def trigger(day, y):
        if day not in sample_set:
            return None
        allowed = day - last[0] >= RL["spacing"]
        act = bool(allowed and decide(day, y))
        log.append((day, rl_state(day, y), int(act)))
        if act:
            last[0] = day
            return (efficacy, 0.0, loss)
        return None

    run = integrate(
        scenario.rhs,
        initial,
        (phase, end),
        cuts=[*seasonal_cuts(scenario, phase, end), *samples],
        trigger=trigger,
        floor=1.0,
        method="LSODA",
        rtol=1e-7,
        max_step=14.0,
        sample=2.0,
    )
    return run, log


def deficit_between(run, a, b):
    """Adult-deficit days: integral of max(0, 1 - N/1000) between two times."""
    t, y = run["t"], run["y"]
    keep = (t >= a) & (t <= b)
    if keep.sum() < 2:
        return 0.0
    return float(trapezoid(np.maximum(0.0, 1 - y[:2, keep].sum(0) / 1000.0), t[keep]))


def transitions(run, log, phase=INTRO, years=YEARS):
    """(state, action, reward, next state, terminal) for every sampling decision of one run."""
    end, stop = phase + years * YEAR, run["end"]
    rows = []
    for k, (day, state, action) in enumerate(log):
        following = log[k + 1][0] if k + 1 < len(log) else stop
        reward = -deficit_between(run, day, following) / 28.0 - RL["pulse_cost"] * action
        if k + 1 < len(log):
            rows.append((state, action, reward, log[k + 1][1], False))
        elif run["floor_time"] is not None:
            # Collapse: charge the discounted value of failing for the rest of the horizon.
            remaining = max(0.0, end - stop) / 28.0
            reward -= (1 - RL["discount"] ** remaining) / (1 - RL["discount"])
            rows.append((state, action, reward, state, True))
        else:
            # Time limit, not a terminal state: bootstrap from the final observed state.
            rows.append((state, action, reward, rl_state(stop, run["final"]), False))
    return rows


def rl_episode(draw, coupling, Q, epsilon, seed):
    model, scenario = draw_scenario(draw, coupling)
    efficacy = float(np.clip(0.95 + draw["offset"], 0, 1))
    initial = initial_state(bee_orbit(model.bees)(INTRO), draw["load"], model, model.brood(INTRO))
    rng = np.random.default_rng(seed)

    def decide(day, y):
        if rng.random() < epsilon:
            return rng.random() < 0.5
        q = Q[rl_state(day, y)]
        return q[1] >= q[0]

    return decision_run(scenario, initial, decide, efficacy, RL["loss"])


def fitted_q(data, Q, sweeps=300):
    """Batch Q-learning (fitted Q-iteration): average the Q-learning target over stored transitions."""
    s, a, r, s2, done = (np.asarray(column) for column in zip(*data))
    index = s * 2 + a
    counts = np.bincount(index, minlength=2 * RL_STATES)
    seen = counts > 0
    for _ in range(sweeps):
        target = r + RL["discount"] * (~done) * Q[s2].max(1)
        flat = Q.reshape(-1)
        update = np.where(
            seen,
            np.bincount(index, weights=target, minlength=2 * RL_STATES) / np.maximum(counts, 1),
            flat,
        )
        change = np.max(abs(update - flat))
        Q = update.reshape(RL_STATES, 2)
        if change < 1e-6:
            break
    return Q, counts.reshape(RL_STATES, 2)


def _training_batch(jobs, Q, epsilon):
    return [
        row
        for draw, coupling, seed in jobs
        for row in transitions(*rl_episode(draw, coupling, Q, epsilon, seed))
    ]


def train_q(rounds, episodes):
    sample = draws(RL["train_draws"], seed=RL["train_seed"])
    rng = np.random.default_rng(RL["train_seed"])
    Q, data, history = np.zeros((RL_STATES, 2)), [], []
    for round_ in range(rounds):
        epsilon = max(0.05, 0.6 * (1 - round_ / max(1, rounds - 1)))
        jobs = [
            (
                sample[int(rng.integers(len(sample)))],
                str(rng.choice(list(COUPLINGS))),
                int(rng.integers(2**31)),
            )
            for _ in range(episodes)
        ]
        chunks = [jobs[i::N_WORKERS] for i in range(N_WORKERS)]
        if N_WORKERS == 1:
            batches = [_training_batch(jobs, Q, epsilon)]
        else:
            batches = Parallel(n_jobs=N_WORKERS, backend="loky")(
                delayed(_training_batch)(chunk, Q, epsilon) for chunk in chunks if chunk
            )
        fresh = [row for batch in batches for row in batch]
        data.extend(fresh)
        Q, counts = fitted_q(data, Q)
        history.append(
            dict(
                round=round_,
                epsilon=epsilon,
                transitions=len(data),
                mean_reward=float(np.mean([row[2] for row in fresh])),
            )
        )
    return Q, counts, history


def greedy_decider(Q, counts):
    Q, counts = np.asarray(Q), np.asarray(counts)

    def decide(day, y):
        s = rl_state(day, y)
        if counts[s].min() == 0:  # an action never tried in this state: fall back to the 3/100 trigger
            return infestation(y) > 3.0
        return Q[s, 1] >= Q[s, 0]

    return decide


def rl_evaluate(draw, Q, counts):
    """Learned, triggered and untreated rules on one held-out draw, plus the two fixed schedules."""
    deciders = {
        "learned": greedy_decider(Q, counts),
        "triggered, uncapped": lambda day, y: infestation(y) > 3.0,
        "untreated": lambda day, y: False,
    }
    efficacy = float(np.clip(0.95 + draw["offset"], 0, 1))
    end, rows = INTRO + YEARS * YEAR, []
    for coupling in COUPLINGS:
        model, scenario = draw_scenario(draw, coupling)
        initial = initial_state(bee_orbit(model.bees)(INTRO), draw["load"], model, model.brood(INTRO))
        for label, decide in deciders.items():
            run, _ = decision_run(scenario, initial, decide, efficacy, RL["loss"])
            outcome = dip_outcomes(run, [1000.0], [14.0], 30.0, end)[0]
            years = (run["end"] - INTRO) / YEAR
            rows.append(
                dict(
                    sample=draw["sample"],
                    coupling=coupling,
                    policy=label,
                    collapse=outcome["collapse_day"] is not None,
                    dip=outcome["operational_failure"] is not None,
                    pulses=len(run["actions"]),
                    years=years,
                )
            )
        for label, days in (
            ("fixed for protection, days 245 + 294", (245, 294)),
            ("fixed for suppression, days 20 + 105", (20, 105)),
        ):
            _, result = finite_run(
                scenario,
                Policy("fixed", days, efficacy, loss=RL["loss"]),
                draw["load"],
                initial=initial,
            )
            rows.append(
                dict(
                    sample=draw["sample"],
                    coupling=coupling,
                    policy=label,
                    collapse=result["collapse_day"] is not None,
                    dip=result["primary_dip"],
                    pulses=result["actions"],
                    years=result["followup_years"],
                )
            )
    return rows


def run_rl(size):
    plan = RL["sizes"][size if size != "cached" else "full"]
    Q, counts, history = train_q(plan["rounds"], plan["episodes"])
    test = draws(plan["test_draws"])  # the same seed as the paired ensemble in Section 5
    if N_WORKERS == 1:
        batches = [rl_evaluate(draw, Q, counts) for draw in test]
    else:
        batches = Parallel(n_jobs=N_WORKERS, backend="loky")(
            delayed(rl_evaluate)(draw, Q, counts) for draw in test
        )
    return dict(
        Q=Q.tolist(), counts=counts.tolist(), history=history, rows=[r for b in batches for r in b]
    )


rl = extension_cache(
    "rl_policy",
    RUN_EXTENSIONS,
    dict(rl=RL, finite_load=experiment_settings("matched")["finite_load"]),
    run_rl,
)
RL_Q, RL_COUNTS = np.asarray(rl["Q"]), np.asarray(rl["counts"])
print(
    f"Q-learning: {rl['history'][-1]['transitions']:,} transitions, "
    f"{int((RL_COUNTS > 0).sum())} of {RL_COUNTS.size} state-action pairs visited"
)


# Learned policy: training, decision map and held-out comparison
from matplotlib.ticker import PercentFormatter

RL_POLICIES = [
    "untreated",
    "fixed for suppression, days 20 + 105",
    "fixed for protection, days 245 + 294",
    "triggered, uncapped",
    "learned",
]
LOAD_LABELS = ["<0.25", "0.25–0.5", "0.5–1", "1–2", "2–3", "3–5", "5–8", ">8"]


def rl_summary(rows):
    table = {}
    for coupling in COUPLINGS:
        for policy in RL_POLICIES:
            sub = [r for r in rows if r["coupling"] == coupling and r["policy"] == policy]
            table[coupling, policy] = dict(
                n=len(sub),
                collapses=sum(r["collapse"] for r in sub),
                dips=sum(r["dip"] for r in sub),
                pulses_per_year=sum(r["pulses"] for r in sub) / max(sum(r["years"] for r in sub), 1e-9),
            )
    return table


def rl_action_map(size_band):
    grid = np.full((RL_LOADS, RL_SLOTS), np.nan)
    for slot in range(RL_SLOTS):
        for load in range(RL_LOADS):
            s = (slot * RL_LOADS + load) * RL_SIZES + size_band
            if RL_COUNTS[s].min() > 0:
                grid[load, slot] = float(RL_Q[s, 1] >= RL_Q[s, 0])
    return grid


def plot_rl_policy():
    fig, axes = plt.subplots(
        1, 3, figsize=(11, 3.9), layout="constrained", gridspec_kw=dict(width_ratios=[0.8, 1, 1])
    )
    rounds = [h["round"] + 1 for h in rl["history"]]
    axes[0].plot(rounds, [h["mean_reward"] for h in rl["history"]], "o-", ms=3.5)
    axes[0].set(xlabel="Training round", ylabel="Reward per decision", title="Training")
    cmap = ListedColormap(["#DDEBF7", "#D55E00"])
    for ax, band, title in ((axes[1], 2, "15,000–30,000 adults"), (axes[2], 3, "Over 30,000 adults")):
        grid = np.ma.masked_invalid(rl_action_map(band))
        ax.set_facecolor(".88")
        ax.pcolormesh(
            np.arange(RL_SLOTS + 1) * 28 - 14,
            np.arange(RL_LOADS + 1),
            grid,
            cmap=cmap,
            vmin=0,
            vmax=1,
            edgecolors="white",
            linewidth=0.6,
        )
        ax.axhline(5, color="k", ls="--", lw=1.2)
        ax.set(title=title, xlabel="Day of year", xlim=(-14, 14 * 28 - 14))
        ax.set_yticks(np.arange(RL_LOADS) + 0.5, LOAD_LABELS if ax is axes[1] else [])
    axes[1].set_ylabel("Mites per 100 adults")
    fig.legend(
        handles=[
            Patch(color="#D55E00", label="treat"),
            Patch(color="#DDEBF7", label="wait"),
            Patch(color=".88", label="Fixed threshold used"),
            plt.Line2D([], [], color="k", ls="--", label="Threshold, 3 per 100 adults"),
        ],
        loc="outside lower center",
        ncols=4,
        fontsize=10,
    )
    show_figure(fig, "rl_policy")


def plot_rl_comparison(table):
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), sharey=True, layout="constrained")
    labels = [
        "No treatment",
        "Calendar for suppression,\ndays 20 and 105",
        "Calendar for protection,\ndays 245 and 294",
        "Monitor and treat,\nno limit",
        "Q-learning",
    ]
    y = np.arange(len(RL_POLICIES))
    for ax, coupling in zip(axes, COUPLINGS):
        rows = [table[coupling, p] for p in RL_POLICIES]
        ax.barh(
            y + 0.2, [r["collapses"] / r["n"] for r in rows], 0.38, color="#222222", label="Collapsed"
        )
        ax.barh(y - 0.2, [r["dips"] / r["n"] for r in rows], 0.38, color="#56B4E9", label="Had a dip")
        ax.text(1.03, -0.55, "Treatments/yr", fontsize=9, color=".35")
        for yi, r in zip(y, rows):
            for offset, count in ((0.2, r["collapses"]), (-0.2, r["dips"])):
                if count == 0:
                    ax.text(0.02, yi + offset, "0%", va="center", fontsize=8.5, color=".35")
            ax.text(1.03, yi, f"{r['pulses_per_year']:.2f}/yr", va="center", fontsize=10)
        ax.set(
            xlim=(0, 1.40), xticks=[0, 0.5, 1], title=HARM_TITLES[coupling], xlabel=f"Test scenarios"
        )
        ax.xaxis.set_major_formatter(PercentFormatter(1))
    axes[0].set_yticks(y, labels)
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2)
    show_figure(fig, "rl_comparison")


rl_table = rl_summary(rl["rows"])
plot_rl_comparison(rl_table)
lines = [
    "| Policy | "
    + " | ".join(c.replace("_", " ") + " collapses / dips / pulses per yr" for c in COUPLINGS)
    + " |",
    "|---|" + "---:|" * len(COUPLINGS),
]
for policy in RL_POLICIES:
    cells = [
        f"{rl_table[c, policy]['collapses']} / {rl_table[c, policy]['dips']} / {rl_table[c, policy]['pulses_per_year']:.2f}"
        for c in COUPLINGS
    ]
    lines.append(f"| {policy} | " + " | ".join(cells) + " |")
display(
    Markdown(
        "\n".join(lines)
        + f"\n\nCounts out of {rl_table['ratio', 'learned']['n']} held-out draws, 2% adult loss per treatment."
    )
)


# Treatment and colony events for the report's three-year example
def policy_timeline():
    model = with_brood_length(BASE, 183)
    years, load, kill = 3, 0.5, 0.99
    end = INTRO + years * YEAR
    initial = initial_state(bee_orbit(model.bees)(INTRO), load, model, model.brood(INTRO))
    policies = [
        ("No treatment", named_policy("untreated", 0)),
        ("Winter", named_policy("winter", kill, loss=0.02)),
        ("Summer, cap-penetrating", named_policy("harsh", kill, day=180, loss=0.05)),
        ("Threshold, max. 2/year", named_policy("adaptive", kill, loss=0.02, max_pulses_per_year=2)),
        ("Threshold, uncapped", named_policy("adaptive", kill, loss=0.02)),
    ]
    traces = {}
    for label, policy in policies:
        traces[label] = finite_run(model, policy, load, initial=initial, years=years)

    learned, _ = decision_run(model, initial, greedy_decider(RL_Q, RL_COUNTS), kill, 0.02, years=years)
    traces["Q-learning"] = learned, dip_outcomes(learned, [1000.0], [14.0], 30.0, end)[0]

    fig, ax = plt.subplots(figsize=(8.2, 2.45), layout="constrained")
    for row, (run, outcome) in enumerate(traces.values()):
        ax.hlines(row, INTRO, run["end"], color="#BDCAD0", lw=1.6)
        days = [action["day"] for action in run["actions"]]
        ax.plot(days, [row] * len(days), "|", ms=10, mew=2, color="#0072B2")
        if outcome["operational_failure"] is not None:
            ax.plot(outcome["operational_failure"], row, "D", ms=5, color="#C47700")
        if outcome["collapse_day"] is not None:
            ax.plot(outcome["collapse_day"], row, "x", ms=7, mew=1.8, color="#292F35")
    ax.set_yticks(range(len(traces)), traces.keys())
    ax.set(
        ylim=(len(traces) - 0.5, -0.5),
        xlim=(INTRO - 10, end + 10),
        xticks=[INTRO, YEAR, 2 * YEAR, 3 * YEAR, end],
        xlabel="Calendar day",
    )
    ax.tick_params(axis="y", length=0, pad=7)
    ax.spines[["left", "right", "top"]].set_visible(False)
    return fig


with plt.rc_context({"savefig.dpi": 220}):
    show_figure(policy_timeline(), "policy_timeline")


def run_introduction(size):
    sample = draws(64 if size == "full" else 4)
    specs = comparison_specs(best_fixed_days(size))
    rows = collect_draws(sample, specs, INTRO_DAYS)
    summary = summaries(rows)
    for phase, coupling in product(INTRO_DAYS, COUPLINGS):
        group = [r for r in summary if r["phase"] == phase and r["coupling"] == coupling]
        for metric in ("collapse", "dip"):
            levels = sorted({r[f"{metric}_fraction"] for r in group})
            for row in group:
                row[f"{metric}_rank"] = 1 + levels.index(row[f"{metric}_fraction"])
    reversals = []
    for coupling, metric in product(COUPLINGS, ("collapse", "dip")):
        values = {
            (r["phase"], r["policy"]): r[f"{metric}_fraction"]
            for r in summary
            if r["coupling"] == coupling
        }
        for left, right in combinations([spec["label"] for spec in specs], 2):
            changes = [values[day, left] - values[day, right] for day in INTRO_DAYS]
            if min(changes) < 0 < max(changes):
                reversals.append(
                    dict(
                        coupling=coupling,
                        metric=metric,
                        left=left,
                        right=right,
                        differences=dict(zip(INTRO_DAYS, changes)),
                    )
                )
    return dict(
        draw_seed=SEED,
        draws=sample,
        specs=specs,
        rows=rows,
        summary=summary,
        rank_reversals=reversals,
        paired=matched_effects(rows, specs),
    )


# Introduction-day ranks and Wilson intervals


def introduction_table(result):
    lines = [
        "| Coupling | Day | Policy | Collapse [95% CI] | Rank | Primary dip [95% CI] | Rank |",
        "|---|---:|---|---|---:|---|---:|",
    ]
    for r in sorted(
        result["summary"], key=lambda r: (r["coupling"], r["phase"], r["collapse_rank"], r["dip_rank"])
    ):

        def interval(metric):
            lo, hi = r[f"{metric}_ci"]
            return f"{r[f'{metric}_fraction']:.1%} [{lo:.1%}–{hi:.1%}]"

        lines.append(
            f"| {r['coupling']} | {r['phase']} | {r['policy']} | {interval('collapse')} | "
            f"{r['collapse_rank']} | {interval('dip')} | {r['dip_rank']} |"
        )
    display(Markdown("\n".join(lines)))
    reversals = result["rank_reversals"]
    if reversals:
        matched = [r for r in reversals if r["left"].replace("A", "F", 1) == r["right"]]
        example = max(
            matched or reversals,
            key=lambda r: max(r["differences"].values()) - min(r["differences"].values()),
        )
        changes = ", ".join(f"day {day}: {value:+.1%}" for day, value in example["differences"].items())
        print(
            f"{len(reversals)} strict pairwise reversals. Example: {example['coupling']} {example['metric']}, "
            f"{example['left']} minus {example['right']} ({changes})."
        )
    else:
        print("No strict pairwise rank reversals among the sampled introduction days.")


def plot_introduction(introduction, protection):
    """Collapse fraction against introduction day (64 paired draws per day); dips are tabulated."""
    summary = {
        (r["coupling"], r["phase"], r["policy"]): r
        for r in [*introduction["summary"], *protection["introduction_summary"]]
    }
    days_by_policy = calendar_dates(introduction, protection)
    protection_dates = " and ".join(map(str, days_by_policy["L2/2%"]))
    suppression_dates = " and ".join(map(str, days_by_policy["F2/2%"]))
    chosen = (
        ("A∞/2%", "Monitor and treat, no limit", FAMILY_COLORS["triggered"], "-", "o"),
        ("A2/2%", "Monitor and treat, at most 2 a year", FAMILY_COLORS["triggered"], "--", "^"),
        ("L2/2%", f"Calendar for protection, days {protection_dates}", FAMILY_COLORS["protection"], "-", "s"),
        ("F2/2%", f"Calendar for suppression, days {suppression_dates}", FAMILY_COLORS["suppression"], "-", "v"),
    )
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), sharex=True, sharey=True, layout="constrained")
    days = np.array(INTRO_DAYS)
    for ax, coupling in zip(axes, COUPLINGS):
        for name, label, color, ls, marker in chosen:
            group = [summary[coupling, d, name] for d in INTRO_DAYS]
            y = np.array([g["collapse_fraction"] for g in group])
            lo_, hi_ = np.array([g["collapse_ci"] for g in group]).T
            ax.fill_between(days, lo_, hi_, color=color, alpha=0.08, lw=0)
            ax.plot(
                days,
                y,
                ls=ls,
                marker=marker,
                color=color,
                ms=5,
                lw=1.5,
                label=label if ax is axes[0] else None,
            )
        ax.axvline(INTRO, color=".75", lw=0.8, zorder=0)
        ax.set(
            ylim=(-0.04, 1.04),
            xticks=INTRO_DAYS,
            title=HARM_TITLES[coupling],
            xlabel="Day mites are introduced",
        )
    axes[0].set_ylabel("Fraction of colonies collapsed")
    axes[0].text(INTRO + 4, 0.5, "dates tuned\nfor day 125", fontsize=7.5, color=".45")
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="outside lower center",
        ncols=4,
        frameon=False,
        fontsize=8.5,
    )
    show_figure(fig, "introduction_day")


def protection_by_day(result, protection):
    """Collapse and dip fractions at 2% cost by introduction day, including protection-optimised arms."""
    summary = {
        (r["coupling"], r["phase"], r["policy"]): r
        for r in [*result["summary"], *protection["introduction_summary"]]
    }
    names = ["A1/2%", "F1/2%", "L1/2%", "A2/2%", "F2/2%", "L2/2%"]
    lines = ["| Coupling | Day | " + " | ".join(names) + " |", "|---|---:|" + "---|" * len(names)]
    for coupling, day in product(COUPLINGS, INTRO_DAYS):
        cells = [summary[coupling, day, name] for name in names]
        lines.append(
            f"| {coupling.replace('_', ' ')} | {day} | "
            + " | ".join(f"{r['collapse_fraction']:.0%} / {r['dip_fraction']:.0%}" for r in cells)
            + " |"
        )
    return "\n".join(lines) + "\n\nCollapse / primary-dip fractions over the 64 introduction-day draws."


introduction = cache_result("introduction", RUN_HEAVY, run_introduction)
plot_introduction(introduction, protection)
introduction_table(introduction)
display(Markdown(protection_by_day(introduction, protection)))
