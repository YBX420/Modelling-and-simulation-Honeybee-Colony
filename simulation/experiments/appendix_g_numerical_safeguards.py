# Live regression anchors and internal consistency


def scaled_mite_endpoint(model):
    scale, sigma = model.reference_N, model.emergence
    initial = initial_state(bee_orbit(model.bees)(0), 0.5, model, False)
    cuts = sorted({0, YEAR, *seasonal_cuts(model, 0, YEAR)})
    y = initial / scale
    for a, b in zip(cuts[:-1], cuts[1:]):
        brood = model.brood((a + b) / 2)
        nu = model.offspring if brood else 1.0
        delta = (model.delta if brood else model.delta_w) / sigma

        def scaled_rhs(tau, state):
            vp, vr = state[2:]
            invasion = model.invasion * scale * state[:2].sum() / sigma if brood else 0.0
            adults = model.rhs(tau / sigma, state * scale)[:2] / (sigma * scale)
            return np.r_[adults, nu * vr - (invasion + delta) * vp, invasion * vp - vr]

        sol = solve_ivp(scaled_rhs, (a * sigma, b * sigma), y, method="Radau", rtol=1e-10, atol=1e-12)
        if not sol.success:
            raise RuntimeError(sol.message)
        y = sol.y[:, -1]
    dimensional = simulate(model, initial, (0, YEAR), sample=YEAR, rtol=1e-10)["y"][:, -1]
    return float(np.max(abs(y * scale - dimensional)))


def outcome_examples():
    initial = [1300.0, 0.0, 0.0, 0.0]
    rhs = lambda t, y: np.array([2 * (t - 20), 0, 0, 0])
    run = integrate(rhs, initial, (0, 80), cuts=[45], sample=1.0, floor=1.0)
    collapsed = integrate(rhs, initial, (0, 80), sample=1.0, floor=1.0, pulses=[(70, 0, 0, 1.0)])
    examples = [(run, 30.0, 80), (run, 14.0, 80), (run, 14.0, 59), (collapsed, 14.0, 80)]
    return [dip_outcomes(path, [1000.0], [dwell], 30.0, end)[0] for path, dwell, end in examples]


# Cache recomputation and production-tolerance checks


VERIFY_SPECS = ("F1/2%", "A2/2%", "Original adaptive")
BOUNDARY_LOAD = (
    4.7519775390625  # harsh healthy-size bracket: minimum 981 adults, below 1,000 for under 14 days
)


def finite_outcome(model, policy, initial, *, rtol, max_step, phase=INTRO):
    """Primary outcome of finite_run with adjustable LSODA settings."""
    end = phase + YEARS * YEAR
    run = policy_run(
        initial,
        model,
        policy,
        (phase, end),
        floor=1.0,
        method="LSODA",
        rtol=rtol,
        max_step=max_step,
        sample=2.0,
    )
    return dip_outcomes(run, [1000.0], [14.0], 30.0, end)[0]


def day_gap(a, b):
    if (a is None) != (b is None):
        return np.inf
    return 0.0 if a is None else abs(a - b)


def verification_draws(matched):
    """Use the first draw in each quarter, or every draw in a smaller ensemble."""
    draws = matched["draws"]
    count = min(4, len(draws))
    return [draws[i * len(draws) // count] for i in range(count)]


def recompute_matched(matched):
    """Rerun representative paired draws with the current code and compare with the cache."""
    specs = [spec for spec in matched["specs"] if spec["label"] in VERIFY_SPECS]
    cached = {(r["sample"], r["coupling"], r["policy"]): r for r in matched["rows"]}
    rows = [
        row for draw in verification_draws(matched) for row in policy_draw(draw, specs, (INTRO,))
    ]
    pairs = [(row, cached[row["sample"], row["coupling"], row["policy"]]) for row in rows]
    same = all(
        a["dip_classification"] == b["dip_classification"] and a["primary_dip"] == b["primary_dip"]
        for a, b in pairs
    )
    gap = max(day_gap(a["collapse_day"], b["collapse_day"]) for a, b in pairs)
    return dict(
        runs=len(pairs),
        classes=sorted({a["dip_classification"] for a, _ in pairs}),
        same_classes=same,
        collapse_gap=gap,
    )


def tolerance_check(matched):
    """Production LSODA (rtol 1e-7, max step 14 d) against rtol 1e-9 and max step 7 d."""
    specs = [spec for spec in matched["specs"] if spec["label"] in VERIFY_SPECS]
    cases = []
    for draw in verification_draws(matched)[:2]:
        model = draw_model(draw)
        efficacy = float(np.clip(0.95 + draw["offset"], 0, 1))
        initial = initial_state(bee_orbit(model.bees)(INTRO), draw["load"], model, model.brood(INTRO))
        for (coupling, (lo, hi)), spec in product(COUPLINGS.items(), specs):
            scenario = model.with_(coupling=coupling, c=lo + draw["harm"] * (hi - lo))
            cases.append((scenario, resolve_policy(spec, efficacy), initial))
    seasonal = with_brood_length(BASE, 183)
    cases.append(
        (
            seasonal,
            named_policy("harsh", 0.99, day=180, loss=0.05),
            initial_state(bee_orbit(BASE.bees)(INTRO), BOUNDARY_LOAD, seasonal, seasonal.brood(INTRO)),
        )
    )
    pairs = [
        (
            finite_outcome(*case, rtol=1e-7, max_step=14.0),
            finite_outcome(*case, rtol=1e-9, max_step=7.0),
        )
        for case in cases
    ]
    boundary = pairs[-1]
    return dict(
        runs=len(pairs),
        same_classes=all(a["dip_classification"] == b["dip_classification"] for a, b in pairs),
        collapse_gap=max(day_gap(a["collapse_day"], b["collapse_day"]) for a, b in pairs),
        boundary_classes=[boundary[0]["dip_classification"], boundary[1]["dip_classification"]],
        boundary_minimum=[boundary[0]["minimum_population"], boundary[1]["minimum_population"]],
    )


def verify_models():
    checks = {}

    def check(name, actual, expected, tolerance):
        error = float(np.max(abs(np.asarray(actual, float) - np.asarray(expected, float))))
        checks[name] = dict(
            actual=np.asarray(actual).tolist(),
            expected=expected,
            tolerance=tolerance,
            passed=error <= tolerance,
        )

    check("Khoury critical m", KHOURY.m_crit(), 0.355, 0.001)
    check("Khoury adults at m=0.24", khoury_eq.sum(), 8458.0, 1.0)
    check("Khoury scaled trajectory", khoury_scale_error, 0.0, 0.001)
    check("Booton fold", fold_state[2], 287.72, 0.01)
    check("Booton stable point at 150", booton_stable, [21643.0, 8380.0], 2.0)
    check("Booton saddle at 150", booton_saddle, [2927.0, 1064.0], 2.0)
    check("Seasonal Booton fold", seasonal_fold["mu"], 131.72, 0.05)
    check("Constant-colony mite threshold", BASE.invasion_threshold(), 1786.0, 1.0)
    check("RK4 order on last halving", methods["rk4_orders"][-1], 4.05, 0.25)
    check("RK4 divergence at four-day step", methods["rk4_four_day_diverges"], True, 0.0)
    roundoff = methods["roundoff"]
    check(
        "Float32 round-off floor at least 1e3 above float64",
        roundoff["float32_floor"] >= 1e3 * roundoff["float64_floor"],
        True,
        0.0,
    )
    seasonal = with_brood_length(BASE, 183)
    adiabatic_errors = [abs(r["untreated_relative_error"]) for r in adiabatic["rows"]] + [
        abs(k["relative_error"]) for r in adiabatic["rows"] for k in r["kill_scan"]
    ]
    check("Adiabatic multiplier error, untreated and day-20 kill scan", max(adiabatic_errors), 0.0, 0.1)
    check("Scaled seasonal endpoint", scaled_mite_endpoint(seasonal), 0.0, 0.001)
    boundaries = [
        100
        * critical_efficacy(
            20, "winter", MiteFlow(with_brood_length(BASE, length), bee_orbit(BASE.bees))
        )
        for length in LENGTHS
    ]
    check("Winter critical kill percentages", boundaries, [95.0, 97.65, 98.88], 0.02)
    check("Winter phoretic-only multiplier at 99% kill and 183 days", winter_rho, 0.892409, 0.002)
    diagnostic = Policy("diagnostic", (20,), 0.99, brood_kill=True)
    check(
        "Diagnostic multiplier with 99% kill in both mite compartments",
        rho(mite_monodromy(seasonal, policy=diagnostic)),
        0.872,
        0.002,
    )
    harsh = named_policy("harsh", 0.99, day=180, loss=0.05)
    orbit = _treated_bees(BASE.bees, ((180, 0.05),))
    initial = np.r_[orbit(0), 0.0, 0.0]
    final = policy_run(initial, seasonal, harsh, (0, YEAR), method="Radau", rtol=1e-9)["final"]
    check("Harsh mite-free orbit closes", final, initial.tolist(), 0.001)
    a, b = seasonal.winter_end, seasonal.winter_start
    winter, summer = seasonal.matrix(25000.0, False), seasonal.matrix(25000.0, True)
    expected = expm(winter * (YEAR - b)) @ expm(summer * (b - a)) @ expm(winter * a)
    check(
        "Annual linear map matches exponential products",
        np.max(abs(mite_monodromy(seasonal, lambda _: 25000.0) - expected)),
        0.0,
        1e-8,
    )
    initial = initial_state(bee_orbit(BASE.bees)(125), 0.5, seasonal, True)
    finals = [
        policy_run(initial, seasonal, harsh, (125, 490), method=method, rtol=1e-9)["final"]
        for method in ("Radau", "BDF")
    ]
    check("Radau agrees with BDF", np.max(abs(finals[0] - finals[1])), 0.0, 0.1)
    examples = outcome_examples()
    check(
        "All four classes represented",
        [r["dip_classification"] for r in examples] == list(OUTCOMES),
        True,
        0.0,
    )
    check("Collapse preserves earlier recovery", examples[-1]["recovery_confirmed"], 60.0, 1e-6)
    clock = adaptive_clock(
        named_policy("adaptive", 0.95, max_pulses_per_year=1, sampling_interval=14, loss=0.02)
    )
    check(
        "Adaptive strict trigger, calendar cap, cross-year spacing",
        [
            clock(day, measure)
            for day, measure in [(350, 3), (364, 4), (365, 4), (379, 4), (393, 4), (421, 4)]
        ],
        [False, True, False, False, True, False],
        0.0,
    )
    recomputed = recompute_matched(matched)
    check(
        "Recomputed matched draws reproduce cached outcome classes",
        recomputed["same_classes"],
        True,
        0.0,
    )
    check(
        "Recomputed matched draws: largest collapse-day difference",
        recomputed["collapse_gap"],
        0.0,
        0.5,
    )
    tolerance = tolerance_check(matched)
    check("Tighter LSODA settings keep every outcome class", tolerance["same_classes"], True, 0.0)
    check(
        "Tighter LSODA settings: largest collapse-day difference", tolerance["collapse_gap"], 0.0, 1.0
    )
    check(
        "Near-boundary harsh load keeps its minimum adults",
        tolerance["boundary_minimum"],
        [980.9, 980.9],
        1.0,
    )
    bands = {row["coupling"]: row["october_band"] for row in calibration["couplings"]}
    check("October-only ratio harm interval", bands["ratio"], [0.1002, 0.1822], 0.002)
    check("October-only mass-action harm interval", bands["mass_action"], [1.478, 2.687], 0.01)
    return checks


checks = verify_models()


lines = ["| Check | Observed | Target | Tolerance | Result |", "|---|---|---|---:|---|"]


for name, r in checks.items():
    actual = ", ".join(f"{value:.7g}" for value in np.atleast_1d(r["actual"]).ravel())
    lines.append(
        f"| {name} | {actual} | {r['expected']} | {r['tolerance']:g} | {'PASS' if r['passed'] else 'FAIL'} |"
    )


display(Markdown("\n".join(lines)))


mite_rate = max(np.linalg.eigvals(BASE.matrix(BASE.reference_N)).real)


mite_scales = dict(
    capped_days=1 / BASE.emergence,
    phoretic_days=1 / (BASE.invasion * BASE.reference_N + BASE.delta),
    doubling_days=float(np.log(2) / mite_rate),
    emergence_times_183=183 * BASE.emergence,
)


verification = dict(
    checks=checks,
    methods=methods,
    animation=animation_summary,
    mite_scales=mite_scales,
    khoury_scales=khoury_scale,
    khoury_eigenvalues=np.real_if_close(khoury_eigs).real.tolist(),
    seasonal_fold=seasonal_fold,
    critical_slowing_exponent=csd_exponent,
    multiscale=multiscale,
    adiabatic=adiabatic,
    ramp_final_adults=float(ramp.y[:, -1].sum()),
)


(OUTPUTS / "checks.json").write_text(
    json.dumps(verification, indent=2, allow_nan=False), encoding="utf-8"
)


assert all(r["passed"] for r in checks.values()), [
    name for name, r in checks.items() if not r["passed"]
]
