class MiteFlow:
    """Cache short transitions so grid evaluation avoids ill-conditioned year inverses."""

    def __init__(self, model, orbit, jump_days=()):
        cuts = sorted({0.0, YEAR, *range(15, YEAR, 15), *jump_days, *seasonal_cuts(model, 0, YEAR)})
        self.pieces = [(a, b, _transition(model, orbit, a, b)) for a, b in zip(cuts[:-1], cuts[1:])]
        self.transitions = {}

    def matrix(self, start, end):
        key = (start, end)
        if key in self.transitions:
            return self.transitions[key]
        phi = np.eye(2)
        for a, b, dense in self.pieces:
            lo, hi = max(a, start), min(b, end)
            if lo < hi:
                right = dense(hi).reshape(2, 2)
                if lo > a:
                    left = dense(lo).reshape(2, 2)
                    right = np.linalg.solve(left.T, right.T).T
                phi = right @ phi
        self.transitions[key] = phi
        return phi

    def monodromy(self, policy=None):
        pulses = [] if policy is None or policy.trigger is not None else policy.pulses(0, YEAR)
        if any(loss for _, _, _, loss in pulses):
            raise ValueError("adult-loss policies require mite_monodromy on the treated orbit")
        start, phi = 0.0, np.eye(2)
        for day, p, r, _ in pulses:
            phi = np.diag([1 - p, 1 - r]) @ self.matrix(start, day) @ phi
            start = day
        return self.matrix(start, YEAR) @ phi


def critical_efficacy(day, kind, flow, *, harsh_untreated_multiplier=None):
    """Return a kill fraction, or None when no feasible efficacy crosses one."""
    if kind == "harsh":
        if harsh_untreated_multiplier is None:
            raise ValueError("harsh thresholds require the adult-loss orbit multiplier")
        multiplier = lambda p: (1 - p) * harsh_untreated_multiplier
    else:
        return policy_boundary(flow, named_policy(kind, 0.0, day))
    if multiplier(0) <= 1:
        return 0.0
    if multiplier(1) > 1:
        return None
    return brentq(lambda p: multiplier(p) - 1, 0, 1, xtol=1e-10)


def policy_boundary(flow, policy):
    """Return the shared efficacy at the local threshold of a fixed zero-loss policy."""
    if policy.trigger is not None or not policy.days:
        return None

    def invasion_margin(efficacy):
        trial = Policy(policy.name, policy.days, efficacy, policy.brood_kill, policy.loss)
        return rho(flow.monodromy(trial)) - 1

    if invasion_margin(0) <= 0:
        return 0.0
    if invasion_margin(1) > 0:
        return None
    return brentq(invasion_margin, 0, 1, xtol=1e-10)


# Invasion explorer
def invasion_explorer(brood_days, efficacy, pulse_day, policy):
    model = with_brood_length(BASE, brood_days)
    if policy == "untreated":
        schedule = named_policy(policy, 0.0)
    elif policy == "split":
        schedule = Policy(policy, tuple(sorted({20, pulse_day})), efficacy)
    elif policy == "adaptive":
        schedule = named_policy(policy, efficacy)
    else:
        schedule = named_policy(
            policy, efficacy, day=pulse_day, loss=0.05 if policy == "harsh" else 0.0
        )
    matrix = mite_monodromy(model, policy=schedule)
    vals, vectors = np.linalg.eig(matrix)
    seed = abs(vectors[:, np.argmax(abs(vals))].real)
    pulses = schedule.pulses(0, YEAR) if schedule.trigger is None else []
    losses = tuple((day, loss) for day, _, _, loss in pulses if loss)
    orbit = _treated_bees(model.bees, losses) if losses else bee_orbit(model.bees)
    cuts = sorted({0, YEAR, *seasonal_cuts(model, 0, YEAR), *(d for d, *_ in pulses)})
    jumps = {d: np.array([1 - p, 1 - r]) for d, p, r, _ in pulses}
    fig, ax = plt.subplots(figsize=(8, 3.5))
    times, states = [], []
    for a, b in zip(cuts[:-1], cuts[1:]):
        grid = np.linspace(a, b, 60)
        dense = _transition(model, orbit, a, b)
        seed = jumps.get(a, np.ones(2)) * seed
        block = (dense(grid).T.reshape(-1, 2, 2) @ seed).T
        times.extend(grid)
        states.extend(block.T)
        seed = block[:, -1]
    vp, vr = np.asarray(states).T
    ax.plot(times, vp, label="Phoretic")
    ax.plot(times, vr, "--", label="In brood")
    ax.axvspan(model.winter_end, model.winter_start, color="#E69F00", alpha=0.12, label="Brood")
    label = " · adaptive is inactive at rarity" if policy == "adaptive" else ""
    ax.set(
        xlabel="Calendar day",
        ylabel="Relative mite count",
        title=f"Annual multiplier ρ = {rho(matrix):.4f}{label}",
    )
    ax.legend(ncols=3)
    return fig


# Follow a rare introduction through one year.
if SHOW_WIDGETS and widgets is not None:
    widget_panel(
        invasion_explorer,
        dict(
            brood_days=slider(128, 183, 0.5, 183, "Brood days"),
            efficacy=slider(0, 1, 0.01, 0.99, "Kill fraction"),
            pulse_day=slider(0, 364, 1, 20, "Pulse day", integer=True),
            policy=widgets.Dropdown(
                options=["winter", "soft", "harsh", "split", "adaptive", "untreated"],
                description="Policy",
            ),
        ),
    )


show_figure(invasion_explorer(183, 0.99, 20, "winter"), "invasion_explorer")


# Local invasion grid


def linear_row(length, days, efficacies, size):
    model = with_brood_length(BASE, length)
    orbit = bee_orbit(BASE.bees)
    flow = MiteFlow(model, orbit)
    audit = sorted({*range(0, YEAR, 28 if size == "full" else 91), 20, 180, 235, 364})
    exact = [
        rho(mite_monodromy(model, orbit, named_policy("harsh", 0.0, day=d, loss=0.05))) for d in audit
    ]
    harsh = np.interp(days, audit, exact)
    kill = np.repeat(np.eye(2)[None, :, :], len(efficacies), axis=0)
    kill[:, 0, 0] = 1 - efficacies
    grids = {"soft": [], "harsh": [], "split": []}
    for index, day in enumerate(days):
        grids["harsh"].append((1 - efficacies) * harsh[index])
        for kind in ("soft", "split"):
            pulse_days = (day,) if kind == "soft" or day == 20 else sorted((20, day))
            phi, previous = np.eye(2), 0
            for pulse_day in pulse_days:
                phi = kill @ flow.matrix(previous, pulse_day) @ phi
                previous = pulse_day
            grids[kind].append(
                np.max(abs(np.linalg.eigvals(flow.matrix(previous, YEAR) @ phi)), axis=1)
            )
    return dict(
        brood_days=length,
        untreated=rho(flow.monodromy()),
        harsh_orbit_days=audit,
        grids={kind: np.asarray(values).tolist() for kind, values in grids.items()},
    )


def run_invasion(size):
    days = sorted({*range(0, YEAR, 1 if size == "full" else 7), 20, 180, 235, 364})
    efficacies = np.linspace(0, 1, 101 if size == "full" else 41)
    rows = [linear_row(length, days, efficacies, size) for length in LENGTHS]
    return dict(days=days, efficacy=efficacies.tolist(), rows=rows)


def kill_needed(result, row, kind):
    """Kill fraction at which the annual multiplier crosses one, per pulse day (NaN if none <= 100%)."""
    eff = np.asarray(result["efficacy"])
    grid = np.asarray(row["grids"][kind])  # days x efficacy
    out = []
    for values in grid:
        below = np.nonzero(values <= 1)[0]
        if values[0] <= 1:
            out.append(0.0)
        elif not below.size:
            out.append(np.nan)
        else:
            j = below[0]
            x0, x1, y0, y1 = eff[j - 1], eff[j], np.log(values[j - 1]), np.log(values[j])
            out.append(x0 + (x1 - x0) * y0 / (y0 - y1))
    return 100 * np.asarray(out)


def plot_invasion(result, brood_days=183, kills=(0.95, 0.99)):
    """Annual multiplier of rare mites against the day of one pulse, for one brood season."""
    fig, (rate, need) = plt.subplots(
        1, 2, figsize=(12, 3.9), layout="constrained", gridspec_kw=dict(width_ratios=[1.3, 1])
    )
    days = np.asarray(result["days"])
    eff = np.asarray(result["efficacy"])
    row = next(r for r in result["rows"] if r["brood_days"] == brood_days)
    model = with_brood_length(BASE, brood_days)
    for ax in (rate, need):
        ax.axvspan(model.winter_end, model.winter_start, color="#f3ead7", alpha=0.8, lw=0)
    for kill, color in zip(kills, ("#0072B2", "#009E73")):
        j = int(np.argmin(abs(eff - kill)))
        rate.semilogy(
            days,
            np.asarray(row["grids"]["soft"])[:, j],
            color=color,
            lw=2,
            label=f"{kill:.0%} kill, phoretic-only treatment",
        )
        rate.semilogy(
            days,
            np.asarray(row["grids"]["harsh"])[:, j],
            color=color,
            lw=1.2,
            ls="--",
            label=f"{kill:.0%} kill, cap-penetrating treatment",
        )
    rate.axhline(1, color="black", lw=1)
    rate.text(3, 1.12, "$\\rho$ = 1: mites neither grow nor shrink", fontsize=8)
    rate.text(
        model.winter_end + 91,
        0.2,
        "brood season:\nmost mites are\nsealed in cells",
        fontsize=8,
        ha="center",
        color="#8c6d31",
    )
    rate.text(model.winter_start + 4, 25, "brood\nempties", fontsize=7.5, color="#8c6d31")
    rate.set(
        xlim=(0, YEAR - 1),
        ylim=(0.05, 150),
        xlabel="Day of the single yearly treatment",
        ylabel="Yearly multiplier $\\rho$ of rare mites",
        title=f"(a) One treatment a year, {brood_days}-day brood season (untreated $\\rho$ = {row['untreated']:.0f})",
    )
    rate.legend(
        fontsize=7.5, frameon=True, framealpha=0.95, loc="upper left", bbox_to_anchor=(0.0, 0.92)
    )
    for r, color in zip(result["rows"], ("#56B4E9", "#E69F00", "#0072B2")):
        m = with_brood_length(BASE, r["brood_days"])
        winter = days < m.winter_end
        need.plot(
            days[winter],
            kill_needed(result, r, "soft")[winter],
            color=color,
            lw=2,
            label=f"{r['brood_days']:g}-day season",
        )
    need.set(
        xlim=(0, 110),
        ylim=(94, 100),
        xlabel="Day of the single yearly treatment (late winter)",
        ylabel="Phoretic kill needed for $\\rho$ = 1 (%)",
        title="(b) Winter kill needed rises with season length",
    )
    need.legend(fontsize=7.5, frameon=False, loc="lower left")
    show_figure(fig, "invasion")


invasion = cache_result("invasion", RUN_HEAVY, run_invasion)
plot_invasion(invasion)


def annual_map(state, model, policy, *, phase=None, method="Radau", rtol=1e-9):
    """One pre-pulse treatment-day iterate. First crossing is an absorbing map exit."""
    phase = min(policy.days, default=0) if phase is None else phase
    span = phase, phase + YEAR
    if policy.trigger is not None:
        run = policy_run(
            state,
            model,
            policy,
            span,
            sample=YEAR,
            method=method,
            max_step=np.inf,
            rtol=rtol,
            floor=1000.0,
        )
        return dict(state=np.maximum(run["final"], 0.0), collapse=run["floor_time"])
    run = simulate(
        model,
        state,
        span,
        sample=YEAR,
        treatments=policy.pulses(*span),
        method=method,
        rtol=rtol,
        atol=rtol * 0.01,
    )
    return dict(state=np.maximum(run["y"][:, -1], 0.0), collapse=run["collapse"])


def coexistence_point(step, guess):
    """Solve and linearise the positive fixed point in log coordinates."""
    guess = np.asarray(guess, dtype=float)
    if np.any(guess <= 0):
        return None
    origin = np.log(guess)

    def log_step(z):
        # Use local shooting: reject iterates many orders of magnitude away
        # from the trajectory or continuation seed.
        if not np.all(np.isfinite(z)) or np.max(abs(z - origin)) > 9:
            raise ValueError("fixed-point iterate outside positive domain")
        state = np.exp(z)
        result = step(state)
        if result["collapse"] is not None or min(result["state"]) <= 0:
            raise ValueError("fixed-point iterate exits the map")
        return np.log(result["state"])

    try:
        fit = root(lambda z: log_step(z) - z, origin, tol=1e-8, options={"factor": 0.2})
        residual = float(np.max(abs(log_step(fit.x) - fit.x)))
        if residual > 1e-7 or np.exp(fit.x[2:]).sum() < 1e-3:
            return None
        eigenvalues = np.linalg.eigvals(jacobian(log_step, fit.x, rel=2e-5))
    except ValueError:
        return None
    return dict(
        classification="coexistence_cycle",
        state=np.exp(fit.x).tolist(),
        residual=residual,
        multipliers=[[float(v.real), float(v.imag)] for v in eigenvalues],
        stable=bool(max(abs(eigenvalues)) < 1),
    )


# Scaled finite-time Lyapunov trace


def lyapunov_trace(step, initial, scales, perturbations, warmup, windows, extended, tolerance):
    """Advance the state and scaled tangents together; measure after warmup."""
    scales = np.asarray(scales, dtype=float)
    state = np.asarray(initial, dtype=float)
    tangent = np.ones_like(state) / np.sqrt(len(state))
    tracks = [dict(perturbation=h, tangent=tangent.copy(), rates=[], exit=None) for h in perturbations]
    iterates = [state.tolist()]
    estimates = {}
    base_exit = None
    stop = warmup + windows[-1]
    year = 0
    while year < stop:
        year += 1
        base = step(state)
        if base["collapse"] is not None:
            base_exit = dict(year=year, phase=base["collapse"], state=base["state"].tolist())
            break
        for track in tracks:
            if track["exit"] is not None:
                continue
            v = track["tangent"]
            offset = track["perturbation"] * scales
            # Both trial states are physical even if a compartment is zero.
            # Splitting v gives the directional derivative as h tends to zero.
            sides = [
                step(state + offset * np.maximum(sign * v, 0)) if np.any(sign * v > 0) else base
                for sign in (1, -1)
            ]
            exited = next((r for r in sides if r["collapse"] is not None), None)
            if exited is not None:
                track["exit"] = dict(year=year, phase=exited["collapse"], reason="perturbed_map_exit")
                continue
            pushed = (sides[0]["state"] - sides[1]["state"]) / offset
            stretch = np.linalg.norm(pushed)
            if stretch == 0 or not np.isfinite(stretch):
                track["exit"] = dict(year=year, phase=None, reason="invalid_tangent_norm")
                continue
            track["tangent"] = pushed / stretch
            if year > warmup:
                track["rates"].append(float(np.log(stretch)))
        state = base["state"]
        iterates.append(state.tolist())
        measured = year - warmup
        if measured in (*windows, extended):
            estimates[measured] = [
                float(np.mean(t["rates"])) if len(t["rates"]) == measured else None for t in tracks
            ]
        if measured == windows[-1]:
            first, last = (estimates[w] for w in windows[-2:])
            drifting = any(
                a is not None and b is not None and abs(a - b) > tolerance for a, b in zip(first, last)
            )
            signs_disagree = any(
                min(values) < 0 < max(values) for values in estimates.values() if None not in values
            )
            if drifting or signs_disagree:
                stop = warmup + extended
    return dict(
        iterates=iterates,
        map_exit=base_exit,
        tangent_exits=[t["exit"] for t in tracks],
        estimates=[
            dict(years=w, exponents=estimates.get(w, [None] * len(tracks)))
            for w in (*windows, *((extended,) if stop == warmup + extended else ()))
        ],
        extended=stop == warmup + extended,
    )


# Annual-map screen and branch continuation


def trace_map(model, policy, state, burn, kept):
    def step(y):
        return annual_map(y, model, policy, method="DOP853", rtol=2e-9)

    points, rates = [], []
    tangent = np.ones(4) / 2
    for year in range(burn + kept):
        result = step(state)
        nxt = result["state"]
        if result["collapse"] is not None:
            return dict(
                classification="collapse",
                collapse_year=year + 1,
                collapse_phase=result["collapse"] % YEAR,
                points=points,
                lyapunov=None,
                fixed_point=None,
            )
        if year >= burn:
            points.append(nxt.tolist())
            # Directional difference of the annual map. Split v into positive
            # and negative parts to keep both trial states nonnegative.
            h = 0.3
            plus = step(state + h * np.maximum(tangent, 0))
            minus = step(state + h * np.maximum(-tangent, 0))
            if plus["collapse"] is None and minus["collapse"] is None:
                pushed = (plus["state"] - minus["state"]) / h
                stretch = np.linalg.norm(pushed)
                if stretch > 0:
                    tangent = pushed / stretch
                    rates.append(np.log(stretch))
        state = nxt
    fixed = coexistence_point(step, state)
    if fixed is not None:
        classification = "coexistence_cycle"
    elif state[2:].sum() < 1e-3:
        classification = "mite_free_limit"
    else:
        classification = "persistent_unresolved"
    return dict(
        classification=classification,
        collapse_year=None,
        points=points,
        lyapunov=float(np.mean(rates)) if len(rates) == kept else None,
        fixed_point=fixed,
    )


def coupling_sweep(task):
    model, coupling, eff, harm_values, transcritical, bee_radius, invasion_radii, burn, kept = task
    orbit = bee_orbit(model.bees)
    healthy = orbit(20)
    rows = []
    for axis, values in (("efficacy", eff), ("harm", harm_values)):
        branch_seed = None
        group = []
        for value in reversed(values):
            c = value if axis == "harm" else CFG["harm_reference"][coupling]
            p = value if axis == "efficacy" else transcritical - 0.003
            policy = named_policy("winter", p)
            m = model.with_(coupling=coupling, c=c)
            seed = initial_state(orbit(20), 0.2, m, False)
            trace = trace_map(m, policy, seed, burn, kept)
            if trace["fixed_point"] is None and branch_seed is not None:

                def step(y):
                    return annual_map(y, m, policy, method="DOP853", rtol=2e-9)

                trace["fixed_point"] = coexistence_point(step, branch_seed)
            if trace["fixed_point"] is not None:
                branch_seed = trace["fixed_point"]["state"]
            radius = max(bee_radius, invasion_radii[float(p)])
            group.append(
                dict(
                    axis=axis,
                    value=float(value),
                    coupling=coupling,
                    c=float(c),
                    efficacy=float(p),
                    mite_free_cycle=dict(
                        state=np.r_[healthy, 0.0, 0.0].tolist(),
                        spectral_radius=radius,
                        stable=radius < 1,
                    ),
                    **trace,
                )
            )
        rows.extend(reversed(group))
    print(f"Nonlinear sweeps complete for {coupling}", flush=True)
    return rows


def followup_case(task):
    model, row, candidate, invasion_boundary, config = task
    m = model.with_(coupling=row["coupling"], c=row["c"])
    policy = named_policy("winter", row["efficacy"])
    initial = initial_state(bee_orbit(model.bees)(20), 0.2, m, False)

    def step(state):
        return annual_map(state, m, policy, method="DOP853", rtol=config["rtol"])

    warmup = config["warmup_years"]
    tolerance = config["exponent_tolerance_per_year"]
    trace = lyapunov_trace(
        step,
        initial,
        config["scales"],
        config["perturbations"],
        warmup,
        config["measurement_years"],
        config["extended_years"],
        tolerance,
    )
    points = np.asarray(trace["iterates"])
    point = row["mite_free_cycle"]
    source = "mite_free_cycle"
    radius = point["spectral_radius"]
    if row["efficacy"] < invasion_boundary:
        guesses = [points[-1]]
        if row["fixed_point"]:
            guesses.append(row["fixed_point"]["state"])
        point = None
        for guess in guesses:
            point = coexistence_point(step, guess)
            if point:
                break
        source = "coexistence_cycle"
        radius = max(abs(complex(*v)) for v in point["multipliers"]) if point else None
    distances = np.linalg.norm((points - point["state"]) / config["scales"], axis=1) if point else None
    log_radius = float(np.log(radius)) if radius else None
    final = trace["estimates"][-1]["exponents"]
    classification = "unresolved"
    if trace["map_exit"]:
        classification = "exiting"
    elif (
        point
        and point["stable"]
        and distances[-1] <= config["fixed_point_distance_tolerance"]
        and (distances[-1] < distances[warmup] or distances[-1] < 1e-6)
        and all(v is not None and v <= 0 and abs(v - log_radius) <= tolerance for v in final)
    ):
        classification = "converging_to_fixed_point"
    return dict(
        coupling=row["coupling"],
        axis=row["axis"],
        value=row["value"],
        c=row["c"],
        efficacy=row["efficacy"],
        screen_exponent=row["lyapunov"],
        selection=candidate,
        fixed_point_type=source,
        fixed_point=point,
        log_spectral_radius=log_radius,
        scaled_distances=distances.tolist() if distances is not None else None,
        classification=classification,
        **trace,
    )


def continue_mite_branch(model, orbit, rows, boundary):
    config = CFG["lyapunov_followup"]
    flow = MiteFlow(model, orbit)
    free = np.r_[orbit(20), 0.0, 0.0]
    branches = []
    for coupling, c in CFG["harm_reference"].items():
        m = model.with_(coupling=coupling, c=c)
        screen = [
            r
            for r in rows
            if r["coupling"] == coupling
            and r["axis"] == "efficacy"
            and r["fixed_point"]
            and r["efficacy"] < boundary
        ]
        branch = []
        previous = None
        for offset in config["branch_offsets_below_boundary"]:
            policy = named_policy("winter", boundary - offset)

            def step(y):
                return annual_map(y, m, policy, method="DOP853", rtol=config["rtol"])

            closest = min(screen, key=lambda r: abs(r["efficacy"] - policy.efficacy), default=None)
            seed = (
                closest["fixed_point"]["state"] if closest else initial_state(orbit(20), 0.2, m, False)
            )
            point = None
            if previous:
                last_offset, last_state = previous
                point = coexistence_point(step, free + (last_state - free) * offset / last_offset)
            if point is None:
                point = coexistence_point(step, seed)
            if point:
                state = np.asarray(point["state"])
                previous = offset, state
                point["total_mites"] = sum(point["state"][2:])
                point["scaled_distance_to_mite_free"] = float(
                    np.linalg.norm((state - free) / config["scales"])
                )
                point["multipliers"].sort(key=lambda v: -abs(complex(*v)))
            branch.append(
                dict(
                    offset_below_boundary=offset,
                    efficacy=policy.efficacy,
                    mite_free_invasion_multiplier=rho(flow.monodromy(policy)),
                    root=point,
                )
            )
        above = rho(
            flow.monodromy(named_policy("winter", boundary + branch[-1]["offset_below_boundary"]))
        )
        exchange = (
            above < 1
            and all(
                r["root"] and r["root"]["stable"] and r["mite_free_invasion_multiplier"] > 1
                for r in branch
            )
            and all(
                b["root"]["scaled_distance_to_mite_free"] < a["root"]["scaled_distance_to_mite_free"]
                and b["root"]["total_mites"] < a["root"]["total_mites"]
                and 0 < a["root"]["multipliers"][0][0] < b["root"]["multipliers"][0][0] < 1
                for a, b in zip(branch, branch[1:])
            )
        )
        branches.append(
            dict(
                coupling=coupling,
                c=c,
                branch=branch,
                mite_free_multiplier_above=above,
                classification="transcritical" if exchange else "multiplier_one_invasion_boundary",
            )
        )
    return branches


def nonlinear_design(model, orbit, quick, workers):
    cfg = CFG["bifurcation"]
    p_count = 4 if quick else cfg["efficacy_points"]
    c_count = 2 if quick else cfg["harm_points"]
    burn, kept = (6, 6) if quick else (cfg["burn_in_years"], cfg["retained_years"])
    flow = MiteFlow(model, orbit)
    transcritical = critical_efficacy(20, "winter", flow)
    healthy = orbit(20)
    bee_tangent = jacobian(
        lambda state: annual_map(np.r_[state, 0.0, 0.0], model, named_policy("winter", 0.0))["state"][
            :2
        ],
        healthy,
        rel=1e-4,
    )
    bee_radius = rho(bee_tangent)
    offsets = np.array(
        [-0.003, 0.0003]
        if quick
        else [-0.005, -0.004, -0.003, -0.002, -0.001, -0.0003, 0.0003, 0.001, 0.005]
    )
    eff = sorted({0.0, 0.25, 0.5, *np.linspace(0.75, 1, p_count), *(transcritical + offsets)})
    values = {*eff, transcritical - 0.003}
    radii = {float(p): rho(flow.monodromy(named_policy("winter", p))) for p in values}
    tasks = [
        (
            model,
            coupling,
            eff,
            np.linspace(*band, c_count),
            transcritical,
            bee_radius,
            radii,
            burn,
            kept,
        )
        for coupling, band in CFG["harm"].items()
    ]
    if workers == 1:
        groups = list(map(coupling_sweep, tasks))
    else:
        groups = Parallel(n_jobs=min(workers, len(tasks)), backend="loky")(
            delayed(coupling_sweep)(task) for task in tasks
        )
    rows = [row for group in groups for row in group]

    survivors = [r for r in rows if r["lyapunov"] is not None]
    positive = [r for r in survivors if r["lyapunov"] > 0.0]
    candidates = []
    for axis, coupling in product(("efficacy", "harm"), CFG["harm"]):
        group = [r for r in rows if r["axis"] == axis and r["coupling"] == coupling]
        for left, right in zip(group[:-1], group[1:]):
            if not left["fixed_point"] or not right["fixed_point"]:
                continue
            for target, event in ((1.0, "fold_or_branch_crossing"), (-1.0, "period_doubling")):
                closest = []
                for row in (left, right):
                    ev = [x for x, y in row["fixed_point"]["multipliers"] if abs(y) < 1e-5]
                    closest.append(min(ev, key=lambda x: abs(x - target)) if ev else None)
                if None not in closest and (closest[0] - target) * (closest[1] - target) <= 0:
                    candidates.append(
                        dict(
                            axis=axis,
                            coupling=coupling,
                            event=event,
                            parameter_bracket=[left["value"], right["value"]],
                            real_multipliers=closest,
                        )
                    )
    return rows, dict(
        winter_invasion_boundary=transcritical,
        finite_exponents=len(survivors),
        positive_finite_exponents=len(positive),
        coexistence_bifurcation_candidates=candidates,
    )


def dynamics_followup(model, orbit, rows, dynamics, quick, workers):
    boundary = dynamics["winter_invasion_boundary"]
    config = CFG["lyapunov_followup"].copy()
    smoke = config.pop("quick")
    if quick:
        config.update(smoke)
    tasks = [
        (model, row, "positive_screen", boundary, config)
        for row in rows
        if row["lyapunov"] is not None and row["lyapunov"] > 0
    ]
    for coupling in CFG["harm"]:
        candidates = [
            r
            for r in rows
            if r["coupling"] == coupling
            and r["axis"] == "efficacy"
            and r["efficacy"] > boundary
            and r["lyapunov"] is not None
        ]
        stable = min(candidates, key=lambda r: r["lyapunov"])
        tasks.append((model, stable, "stable_control", boundary, config))
    if workers == 1:
        cases = list(map(followup_case, tasks))
    else:
        cases = Parallel(n_jobs=workers, backend="loky")(delayed(followup_case)(task) for task in tasks)
    branches = continue_mite_branch(model, orbit, rows, boundary)
    return dict(followup_protocol=config, cases=cases, branch_continuation=branches)


# Annual-map experiment and figures


CFG = {
    "harm": COUPLINGS,
    "harm_reference": {"ratio": BASE.c, "mass_phoretic": BASE.c, "mass_action": 2.085},
    "bifurcation": dict(burn_in_years=30, retained_years=30, efficacy_points=19, harm_points=13),
    "lyapunov_followup": dict(
        scales=[25000, 25000, 250, 250],
        warmup_years=200,
        measurement_years=[50, 100, 200],
        extended_years=400,
        perturbations=[1e-5, 1e-6],
        exponent_tolerance_per_year=0.01,
        fixed_point_distance_tolerance=0.001,
        rtol=2e-11,
        branch_offsets_below_boundary=[0.001, 0.0005, 0.00025],
        quick={},
    ),
}


def run_dynamics(size):
    model = with_brood_length(BASE, 183)
    orbit = bee_orbit(model.bees)
    rows, screen = nonlinear_design(model, orbit, size != "full", N_WORKERS)
    followup = dynamics_followup(model, orbit, rows, screen, False, N_WORKERS) if size == "full" else {}
    return dict(rows=rows, **screen, **followup)


def plot_dynamics(result):
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6), sharex="row", layout="constrained")
    boundary = result["winter_invasion_boundary"]
    shown = [
        r["efficacy"]
        for r in result["rows"]
        if r["axis"] == "efficacy" and (r["points"] or r["lyapunov"] is not None)
    ]
    xlim = (min(shown) - 0.002, 1.002)
    for col, coupling in enumerate(COUPLINGS):
        rows = [r for r in result["rows"] if r["axis"] == "efficacy" and r["coupling"] == coupling]
        top, bottom = axes[:, col]
        for row in rows:
            p = row["efficacy"]
            mites = [sum(state[2:]) for state in row["points"]]
            if mites:
                top.scatter([p] * len(mites), mites, s=7, color="#0072B2")
            if row["fixed_point"]:
                top.plot(p, sum(row["fixed_point"]["state"][2:]), "o", mfc="none", mec=".2", ms=5)
            if row["lyapunov"] is not None:
                bottom.plot(p, row["lyapunov"], "o", color="#0072B2", ms=4)
        for ax in (top, bottom):
            ax.axvline(boundary, color=".5", ls="--")
        top.set_yscale("symlog", linthresh=1)
        top.set(
            title={
                "ratio": "Ratio harm",
                "mass_phoretic": "Phoretic mass harm",
                "mass_action": "Mass-action harm",
            }[coupling],
            ylim=(0, None),
            xlim=xlim,
        )
        top.set_yticks([0, 1, 10, 100, 1000, 10000], ["0", "1", "10", "$10^2$", "$10^3$", "$10^4$"])
        bottom.axhline(0, color=".5", ls=":")
        bottom.set(xlabel="Winter kill fraction per treatment", xlim=xlim)
    axes[0, 0].set_ylabel("Mites on yearly map (count)")
    axes[1, 0].set_ylabel("Screen exponent (per year)")
    show_figure(fig, "return_map")


dynamics = cache_result("dynamics", RUN_HEAVY, run_dynamics)
plot_dynamics(dynamics)
print(f"Winter multiplier-one boundary: {dynamics['winter_invasion_boundary']:.4%}")
print(
    f"Positive short Lyapunov estimates: {dynamics['positive_finite_exponents']} of {dynamics['finite_exponents']}"
)


# Cobweb of the annual map projected on total mites


def cobweb_orbits(efficacies=(0.972, 0.9868, 0.995), years=60):
    model = with_brood_length(BASE, 183)
    orbit = bee_orbit(model.bees)
    out = []
    for p in efficacies:
        policy = named_policy("winter", p)
        state = initial_state(orbit(20), 0.2, model, False)
        mites, exit_year = [float(state[2:].sum())], None
        for year in range(years):
            step = annual_map(state, model, policy, method="DOP853", rtol=2e-9)
            if step["collapse"] is not None:
                exit_year = year + 1
                break
            state = step["state"]
            mites.append(float(state[2:].sum()))
        out.append(
            dict(
                efficacy=p,
                mites=mites,
                exit_year=exit_year,
                multiplier=rho(mite_monodromy(model, orbit, policy)),
            )
        )
    return out


def plot_cobweb(orbits):
    fig, (web, series) = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained")
    for entry, color in zip(orbits, ("#D55E00", "#0072B2", "#009E73")):
        m = np.maximum(entry["mites"], 1e-3)
        fate = (
            f"exits map in year {entry['exit_year']}"
            if entry["exit_year"]
            else "settles on coexistence cycle"
            if m[-1] > 1
            else "decays to mite-free cycle"
        )
        label = f"kill {entry['efficacy']:.2%} · ρ = {entry['multiplier']:.3f} · {fate}"
        # Staircase (m0, m0) -> (m0, m1) -> (m1, m1) -> (m1, m2) -> ...
        web.plot(np.repeat(m, 2)[:-1], np.r_[m[0], np.repeat(m[1:], 2)], color=color, lw=0.9)
        web.plot(m[:-1], m[1:], "o", ms=3, color=color, label=label)
        if entry["exit_year"]:
            web.plot(m[-1], m[-1], "X", ms=9, color=color)
        series.semilogy(range(len(m)), m, "o-", ms=3, color=color, label=label)
    lo, hi = 1e-3, 3e4
    web.loglog([lo, hi], [lo, hi], color=".4", lw=0.8)
    web.set(
        xlim=(lo, hi),
        ylim=(lo, hi),
        xlabel="Total mites $V_P+V_R$ in year n (count)",
        ylabel="Total mites in year n+1 (count)",
        title="Cobweb on the stroboscopic map",
    )
    series.set(
        xlabel="Year n (sampled just before the day-20 treatment)",
        ylabel="Total mites (count)",
        ylim=(lo, hi),
        title="Iterates",
    )
    series.legend(fontsize=7.5, loc="lower right")
    show_figure(fig, "poincare")
    return orbits


cobweb = plot_cobweb(cobweb_orbits())
for entry in cobweb:
    print(
        f"kill {entry['efficacy']:.4f}: rho {entry['multiplier']:.4f}, exit year {entry['exit_year']}, "
        f"final mites {entry['mites'][-1]:.4g}"
    )


def plot_transcritical(result, orbits):
    """Bifurcation diagram of the annual map in winter kill, and a cobweb of three orbits."""
    fig, (top, web) = plt.subplots(1, 2, figsize=(12, 4.3), layout="constrained")
    boundary = 100 * result["winter_invasion_boundary"]
    lo, hi = 98.2, 99.45
    exits = {}
    for coupling in COUPLINGS:
        rows = [r for r in result["rows"] if r["axis"] == "efficacy" and r["coupling"] == coupling]
        branch = next(b for b in result["branch_continuation"] if b["coupling"] == coupling)
        pts = [
            (
                100 * r["efficacy"],
                sum(r["fixed_point"]["state"][2:]),
                abs(complex(*max(r["fixed_point"]["multipliers"], key=lambda v: abs(complex(*v))))),
            )
            for r in rows
            if r["fixed_point"] and r["efficacy"] < result["winter_invasion_boundary"]
        ]
        pts += [
            (100 * b["efficacy"], b["root"]["total_mites"], abs(complex(*b["root"]["multipliers"][0])))
            for b in branch["branch"]
            if b["root"]
        ]
        pts = sorted(pts) + [(boundary, 0.0, 1.0)]
        p, m, lead = map(np.asarray, zip(*pts))
        color = HARM_COLORS[coupling]
        stable = lead < 1 + 1e-9
        top.plot(
            p, m, "-", color=color, lw=1.8, label=f"coexistence cycle, {HARM_TITLES[coupling].lower()}"
        )
        top.plot(p[stable], m[stable], "o", color=color, ms=3.5)
        top.plot(p[~stable], m[~stable], "o", mfc="white", mec=color, ms=4)
        collapsed = [100 * r["efficacy"] for r in rows if r["classification"] == "collapse"]
        exits[coupling] = max(collapsed)
    fail = max(exits.values())
    top.text(
        98.77,
        8600,
        "phoretic mass\nrises to ~25,000 ↑",
        fontsize=7.5,
        color=HARM_COLORS["mass_phoretic"],
        ha="right",
        va="top",
    )
    top.axvspan(lo, fail, color="#222222", alpha=0.12, lw=0)
    top.text((lo + fail) / 2, 5000, "below\n1,000\nadults", ha="center", fontsize=8)
    top.plot(
        [lo, boundary],
        [0, 0],
        color="black",
        ls="--",
        lw=1.5,
        label="mite-free cycle, unstable ($\\rho$ > 1)",
    )
    top.plot(
        [boundary, hi], [0, 0], color="black", lw=2.2, label="mite-free cycle, stable ($\\rho$ < 1)"
    )
    top.plot(boundary, 0, "o", color="black", ms=6, zorder=5)
    top.annotate(
        f"transcritical point:\nbranches cross and\nexchange stability\nat {boundary:.2f}% kill",
        (boundary, 0),
        (99.0, 3000),
        fontsize=8,
        arrowprops=dict(arrowstyle="->", color=".3"),
    )
    top.set(
        xlim=(lo, hi),
        ylim=(-400, 9000),
        xlabel="Winter kill per treatment (%)",
        ylabel="Total mites on the yearly cycle",
        title="(a) Bifurcation diagram of the yearly map",
    )
    top.yaxis.set_major_formatter(THOUSANDS)
    top.legend(fontsize=7.3, loc="upper right", frameon=False)
    top.text(lo + 0.02, -330, "filled markers: stable cycle", fontsize=7, color=".35")
    for entry, color in zip(orbits, ("#D55E00", "#CC79A7", "#56B4E9")):
        m = np.maximum(entry["mites"], 1e-3)
        fate = (
            f"below 1,000 adults in year {entry['exit_year']}"
            if entry["exit_year"]
            else "settles on the coexistence cycle"
            if m[-1] > 1
            else "mites die out"
        )
        web.plot(np.repeat(m, 2)[:-1], np.r_[m[0], np.repeat(m[1:], 2)], color=color, lw=0.9)
        web.plot(
            m[:-1],
            m[1:],
            "o",
            ms=3,
            color=color,
            label=f"{100 * entry['efficacy']:.2f}% kill, $\\rho$ = {entry['multiplier']:.2f}: {fate}",
        )
        if entry["exit_year"]:
            web.plot(m[-1], m[-1], "X", ms=9, color=color)
    web.loglog([1e-3, 3e4], [1e-3, 3e4], color=".4", lw=0.8)
    web.text(2e-3, 6e-3, "year n+1 = year n", fontsize=7.5, color=".35", rotation=37)
    web.set(
        xlim=(1e-3, 3e4),
        ylim=(1e-3, 3e4),
        xlabel="Total mites just before the day-20 treatment, year n",
        ylabel="Total mites, year n+1",
        title="(b) Cobweb of the yearly map (ratio harm)",
    )
    web.legend(fontsize=7.3, loc="upper left", frameon=False)
    return fig


if "branch_continuation" in dynamics:
    show_figure(plot_transcritical(dynamics, cobweb), "transcritical")
else:
    print("The small run shows the yearly map above. The full sweep also traces the coexistence branches.")
