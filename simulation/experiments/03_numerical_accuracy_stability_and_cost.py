_C = np.array([0, 1 / 4, 3 / 8, 12 / 13, 1, 1 / 2])


_A = [
    [],
    [1 / 4],
    [3 / 32, 9 / 32],
    [1932 / 2197, -7200 / 2197, 7296 / 2197],
    [439 / 216, -8, 3680 / 513, -845 / 4104],
    [-8 / 27, 2, -3544 / 2565, 1859 / 4104, -11 / 40],
]


_B4 = np.array([25 / 216, 0, 1408 / 2565, 2197 / 4104, -1 / 5, 0])


_B5 = np.array([16 / 135, 0, 6656 / 12825, 28561 / 56430, -9 / 50, 2 / 55])


def rkf45(f, t_span, y0, rtol=1e-6, atol=1e-6, h0=0.1, hmax=np.inf, max_steps=1_000_000, stop=None):
    """stop(t, y) -> True ends the run early (e.g. colony below a threshold)."""
    t0, t1 = t_span
    fc = Counted(f)
    t, y, h = t0, np.array(y0, dtype=float), h0
    ts, ys, rejected = [t], [y.copy()], 0
    for _ in range(max_steps):
        if t >= t1 or (stop is not None and stop(t, y)):
            break
        h = min(h, t1 - t, hmax)
        k = np.empty((6, y.size))
        for i in range(6):
            yi = y + h * sum(_A[i][j] * k[j] for j in range(i)) if i else y
            k[i] = fc(t + _C[i] * h, yi)
        y4 = y + h * _B4 @ k
        y5 = y + h * _B5 @ k
        scale = atol + rtol * np.maximum(np.abs(y), np.abs(y4))
        err = np.max(np.abs(y5 - y4) / scale)
        if err <= 1.0:
            t, y = t + h, y4
            ts.append(t)
            ys.append(y.copy())
        else:
            rejected += 1
        h *= min(4.0, max(0.1, 0.9 * (err if err > 0 else 1e-10) ** -0.2))
    else:
        raise RuntimeError("rkf45: max_steps exceeded")
    return np.array(ts), np.array(ys), fc.n, rejected


# Convergence, stability and work
def numerical_methods():
    t = 40.0
    p = KHOURY
    ref = reference(p.rhs, (0, t), [9000, 0], t_eval=np.linspace(0.5, t, 80))
    endpoint = ref.y[:, -1]
    fast = max(max(abs(np.linalg.eigvals(jacobian(lambda y: p.rhs(0, y), state)))) for state in ref.y.T)
    steps = np.array([2.0, 1.0, 0.5, 0.25, 0.125])
    rk, rf = [], []
    for step in steps:
        _, values, cost = rk4(p.rhs, (0, t), [9000, 0], step)
        rk.append([step, float(np.max(abs(values[-1] - endpoint))), cost])
    for tol in (1e-3, 1e-5, 1e-7, 1e-9):
        _, values, cost, rejected = rkf45(p.rhs, (0, t), [9000, 0], rtol=tol, atol=tol)
        rf.append([tol, float(np.max(abs(values[-1] - endpoint))), cost, rejected])
    with np.errstate(all="ignore"):
        diverges = not np.isfinite(rk4(p.rhs, (0, t), [9000, 0], 4.0)[1][-1]).all()
    order = np.log2(np.asarray(rk)[:-1, 1] / np.asarray(rk)[1:, 1])
    b = Booton()
    healthy = equilibrium(lambda state: b.rhs(0, state), [21000, 8000])
    stiffness, stiffness_ratio = {}, {}
    for label, initial in (("healthy", healthy), ("near extinction", [0.5, 0.2])):
        explicit = rkf45(b.rhs, (0, 20), initial, rtol=1e-6, atol=1e-6)[2]
        implicit = reference(b.rhs, (0, 20), initial, rtol=1e-6, atol=1e-6).nfev
        stiffness[label] = [explicit / 20, implicit / 20]
        eigenvalues = np.linalg.eigvals(
            jacobian(lambda state: b.rhs(0, state), np.asarray(initial, float))
        )
        rates = np.sort(abs(eigenvalues.real))
        stiffness_ratio[label] = dict(
            eigenvalues=[[float(v.real), float(v.imag)] for v in eigenvalues],
            ratio=float(rates[-1] / rates[0]),
            fastest_rate=float(rates[-1]),
            rk4_step_limit=float(2.785 / rates[-1]),
            fastest_rate_times_window=float(20 * rates[-1]),
        )
    # Round-off floor: same RK4 scheme in float64 and float32 against a tight reference.
    tight = solve_ivp(p.rhs, (0, t), [9000.0, 0.0], method="DOP853", rtol=1e-13, atol=1e-10)
    target = tight.y[:, -1]
    spread = float(
        np.max(abs(target - reference(p.rhs, (0, t), [9000.0, 0.0], rtol=1e-13, atol=1e-10).y[:, -1]))
    )
    fine = 2.0 ** -np.arange(-1, 11)
    roundoff = dict(
        steps=fine.tolist(), reference="DOP853 rtol=1e-13 atol=1e-10", reference_spread=spread
    )
    for name, dtype in (("float64", np.float64), ("float32", np.float32)):
        errors = [
            float(
                np.max(abs(rk4(p.rhs, (0, t), [9000, 0], h, dtype=dtype)[1][-1].astype(float) - target))
            )
            for h in fine
        ]
        roundoff[name] = errors
        roundoff[f"{name}_floor"] = min(errors)
        roundoff[f"{name}_best_step"] = float(fine[np.argmin(errors)])
    return dict(
        rk4=rk,
        rkf45=rf,
        rk4_orders=order.tolist(),
        rk4_stability_day=2.785 / fast,
        rk4_four_day_diverges=diverges,
        stiffness=stiffness,
        stiffness_ratio=stiffness_ratio,
        roundoff=roundoff,
    )


methods = numerical_methods()
rk, rf = np.asarray(methods["rk4"]), np.asarray(methods["rkf45"])
ro = methods["roundoff"]
fine = np.asarray(ro["steps"])
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.5), layout="constrained")
for name, marker, color in (("float64", "o", "C0"), ("float32", "s", "C1")):
    ax[0].loglog(fine, ro[name], marker + "-", color=color, label=f"RK4, {name}")
ax[0].loglog(fine, ro["float64"][2] * (fine / fine[2]) ** 4, "k:", label="Slope 4 (truncation)")
ax[0].axhline(ro["reference_spread"], color=".5", ls="-.", lw=0.8, label="Reference accuracy")
ax[0].annotate(
    "float32: round-off\ntakes over",
    (ro["float32_best_step"], ro["float32_floor"]),
    (1.5e-2, 1e-6),
    fontsize=8,
    arrowprops=dict(arrowstyle="->", color=".3"),
)
ax[0].set(
    xlabel="Step $h$ (days)",
    ylabel="Endpoint error (bees)",
    ylim=(1e-12, 1e2),
    title="(a) Order and round-off floor",
)
ax[1].loglog(rk[:, 2], rk[:, 1], "o-", label="RK4 (fixed step)")
ax[1].loglog(rf[:, 2], rf[:, 1], "s-", label="RKF45 (adaptive)")
ax[1].set(
    xlabel="Right-hand-side evaluations", ylabel="Endpoint error (bees)", title="(b) Cost of accuracy"
)
for panel in ax:
    panel.legend(fontsize=8, frameon=False)
show_figure(fig, "solver_verification")
print("Observed RK4 orders:", np.round(methods["rk4_orders"], 3))
print("RKF45 and Radau evaluations per day:", methods["stiffness"])
print(
    "Round-off floors (bees): float64 {float64_floor:.2g} at h={float64_best_step:g} d, "
    "float32 {float32_floor:.2g} at h={float32_best_step:g} d; reference spread {reference_spread:.2g}".format(
        **ro
    )
)
for label, row in methods["stiffness_ratio"].items():
    print(
        f"Booton {label}: stiffness ratio {row['ratio']:.1f}, fastest rate {row['fastest_rate']:.3g}/day, "
        f"RK4 step limit {row['rk4_step_limit']:.3g} d"
    )


def time_scales():
    bee = sorted(abs(complex(*v).real) for v in methods["stiffness_ratio"]["healthy"]["eigenvalues"])
    mite = np.sort(np.linalg.eigvals(BASE.matrix(BASE.reference_N)).real)[::-1]
    rows = [
        ("Fast adult-bee mode (Booton, μ=150, healthy)", 1 / bee[1]),
        (
            "Phoretic residence 1/(a+δ) at 25,000 adults",
            1 / (BASE.invasion * BASE.reference_N + BASE.delta),
        ),
        ("Mite relaxation onto growing mode 1/(λ₁−λ₂)", 1 / (mite[0] - mite[1])),
        ("Emergence from capped brood 1/s_e", 1 / BASE.emergence),
        ("Mite doubling ln 2/λ₁ at 25,000 adults", np.log(2) / mite[0]),
        ("Slow adult-bee mode (Booton, μ=150, healthy)", 1 / bee[0]),
        ("Brood season, shortest", LENGTHS[0]),
        ("Brood season, longest", LENGTHS[-1]),
        ("Forcing period T", YEAR),
    ]
    ratios = dict(
        emergence_over_period=1 / (BASE.emergence * YEAR),
        relaxation_over_shortest_brood=1 / ((mite[0] - mite[1]) * LENGTHS[0]),
        doubling_over_period=np.log(2) / mite[0] / YEAR,
        bee_stiffness_ratio=methods["stiffness_ratio"]["healthy"]["ratio"],
    )
    return dict(
        rows=[dict(process=p, days=float(d)) for p, d in rows],
        ratios={k: float(v) for k, v in ratios.items()},
    )


multiscale = time_scales()
display(
    Markdown(
        "\n".join(
            ["| Process | Time (days) |", "|---|---:|"]
            + [f"| {r['process']} | {r['days']:.3g} |" for r in multiscale["rows"]]
        )
    )
)
print("Scale ratios:", {k: round(v, 4) for k, v in multiscale["ratios"].items()})
