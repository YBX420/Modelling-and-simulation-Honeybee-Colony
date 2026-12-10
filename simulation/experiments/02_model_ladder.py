# System diagram, coloured by the stage of the model ladder that adds each part
STAGE_COLORS = {1: "#222222", 2: "#8a8a8a", 3: "#0072B2", 4: "#E69F00", 5: "#D55E00", 6: "#7B3294"}
STAGE_NAMES = {
    1: "Stage 1: adult bees",
    2: "Stage 2: stress and crowding",
    3: "Stage 3: seasonal laying",
    4: "Stage 4: mite compartments",
    5: "Stage 5: brood season and mite harm",
    6: "Stage 6: treatment",
}


def system_diagram():
    fig, ax = plt.subplots(figsize=(10.5, 5.4), layout="constrained")
    ax.set(xlim=(0, 10.5), ylim=(-0.3, 5.9))
    ax.axis("off")
    c = STAGE_COLORS
    _box(ax, 2.6, 4.1, "Hive workers", "#e5f1fa", w=2.0, h=0.7, fs=10)
    _box(ax, 7.6, 4.1, "Foragers", "#e5f1fa", w=2.0, h=0.7, fs=10)
    _box(ax, 2.6, 1.4, "Phoretic mites", "#f9e0cf", w=2.2, h=0.7, fs=10)
    _box(ax, 7.6, 1.4, "Brood mites", "#f9e0cf", w=2.2, h=0.7, fs=10)
    _arrow(
        ax,
        (3.6, 4.1),
        (6.6, 4.1),
        "recruitment (slowed when\nforagers are plentiful)",
        (5.1, 4.55),
        c[1],
    )
    _arrow(ax, (2.6, 5.75), (2.6, 4.45), "eclosion (new adults)", (2.75, 5.35), c[1], ha="left")
    ax.text(2.75, 5.0, "follows the calendar", fontsize=7.8, color=c[3], ha="left", va="center")
    _arrow(ax, (7.6, 4.45), (7.6, 5.75), "forager death", (7.75, 5.35), c[1], ha="left")
    _arrow(
        ax,
        (1.6, 4.25),
        (0.45, 5.2),
        "stress loss\n(Stage 2 only)",
        (0.25, 5.55),
        c[2],
        ls="--",
        ha="left",
    )
    _arrow(
        ax,
        (8.6, 4.25),
        (9.85, 5.2),
        "stress loss\n(Stage 2 only)",
        (9.0, 5.65),
        c[2],
        ls="--",
        ha="left",
    )
    _arrow(ax, (1.6, 3.95), (0.45, 3.2), "crowding loss", (0.1, 2.95), c[2], ha="left")
    _arrow(
        ax,
        (3.75, 1.55),
        (6.45, 1.55),
        "invasion of brood cells\n(brood season only)",
        (5.1, 2.05),
        c[4],
    )
    _arrow(ax, (6.45, 1.25), (3.75, 1.25), "emergence with daughters", (5.1, 0.95), c[4])
    _arrow(
        ax,
        (2.6, 1.05),
        (2.6, -0.15),
        "phoretic death\n(slower in winter)",
        (2.75, 0.4),
        c[4],
        ha="left",
    )
    _arrow(ax, (4.0, 3.75), (4.0, 1.8), "", None, ".45", ls=":")
    ax.text(
        3.9,
        2.8,
        "colony size sets\nthe invasion rate",
        fontsize=7.8,
        color=".4",
        ha="right",
        va="center",
    )
    _arrow(ax, (3.4, 1.8), (7.0, 3.72), "mite harm:\nextra forager death", (6.0, 2.75), c[5], ha="left")
    _arrow(ax, (0.0, 1.4), (1.45, 1.4), "treatment kills\nphoretic mites", (0.0, 1.95), c[6], ha="left")
    _arrow(
        ax,
        (10.2, 0.2),
        (8.75, 1.1),
        "cap-penetrating\ntreatment also\nkills brood mites",
        (8.95, 0.05),
        c[6],
        ls="--",
        ha="left",
    )
    handles = [plt.Line2D([], [], color=c[k], lw=2.5, label=STAGE_NAMES[k]) for k in STAGE_COLORS]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.0),
        ncols=3,
        frameon=False,
        fontsize=8.5,
    )
    return fig


show_figure(system_diagram(), "system_diagram")


# Khoury parameters and vector field






















































def khoury_nd_rhs(tau, x, lam, s, mu):
    """Non-dimensional Khoury model: h=H/w, f=F/w, tau=alpha t."""
    h, f = x[0], x[1]
    n = h + f
    r = 1 - s * f / np.maximum(n, TINY)
    return np.array([lam * n / (1 + n) - h * r, h * r - mu * f])


# Equilibrium, stability and continuation


def jacobian(f, y, rel=1e-6):
    y = np.asarray(y, float)
    J = np.empty((y.size, y.size))
    for j in range(y.size):
        h = rel * max(abs(y[j]), 1.0)
        e = np.zeros_like(y)
        e[j] = h
        J[:, j] = (f(y + e) - f(y - e)) / (2 * h)
    return J


def equilibrium(f, guess, tol=1e-7):
    """Root of f, polished with Newton steps; accepted only if |f| is tiny."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        y = fsolve(f, guess, xtol=1e-12)
    for _ in range(5):
        y = y - np.linalg.solve(jacobian(f, y), f(y))
    if np.abs(f(y)).max() > tol * max(1.0, np.abs(y).max()):
        raise RuntimeError(f"no equilibrium near {guess}: residual {f(y)}")
    return y


def eig_summary(f, y):
    ev = np.linalg.eigvals(jacobian(f, y))
    lead = ev[np.argmax(ev.real)]
    return ev, lead.real, (-1 / lead.real if lead.real < 0 else np.inf)


def continue_branch(make_f, params, guess):
    """Natural-parameter continuation with secant predictor."""
    out, prev = [], None
    y = np.asarray(guess, float)
    for i, p in enumerate(params):
        if prev is not None and i > 1:
            y = 2 * out[-1][1] - out[-2][1]  # secant predictor
        y = equilibrium(make_f(p), y)
        out.append((p, y))
        prev = y
    return [(p, y) for p, y in out]


def fold(make_f2, guess):
    """Solve f(y; p)=0, det J=0 for (y, p). make_f2(p) -> f(y)."""

    def G(z):
        y, p = z[:-1], z[-1]
        f = make_f2(p)
        return np.append(f(y), np.linalg.det(jacobian(f, y)) * 1e2)

    sol = fsolve(G, guess, xtol=1e-12)
    if np.abs(G(sol)).max() > 1e-6:
        raise RuntimeError(f"fold not converged: residual {G(sol)}")
    return sol


# Khoury equilibrium and scaling
KHOURY = Khoury()
khoury_eq = KHOURY.equilibrium()
khoury_eigs = eig_summary(lambda state: KHOURY.rhs(0, state), khoury_eq)[0]
khoury_scale = KHOURY.nondimensional()
nd = {key: khoury_scale[key] for key in ("lam", "s", "mu")}
t_eval = np.linspace(0, 120, 301)
state = np.array([9000.0, 0.0])
dim = reference(KHOURY.rhs, (0, t_eval[-1]), state, t_eval=t_eval)
scaled = reference(
    lambda tau, y: khoury_nd_rhs(tau, y, **nd),
    (0, t_eval[-1] * KHOURY.alpha),
    state / KHOURY.w,
    t_eval=t_eval * KHOURY.alpha,
    atol=1e-12,
)
khoury_scale_error = float(np.max(abs(dim.y - scaled.y * KHOURY.w)))


def khoury_story():
    fig, (plane, series, branch) = plt.subplots(
        1, 3, figsize=(13, 3.8), layout="constrained", gridspec_kw=dict(width_ratios=[1.1, 1.0, 1.0])
    )
    hmax, fmax = 9000, 5000
    H, F = np.meshgrid(np.linspace(1, hmax, 28), np.linspace(1, fmax, 24))
    dH, dF = KHOURY.rhs(0, np.array([H, F]))
    plane.streamplot(H, F, dH, dF, color="#b9c7d6", density=1.0, linewidth=0.7, arrowsize=0.8)
    hg = np.linspace(1, hmax, 400)
    fg = np.linspace(1, fmax, 400)
    HH, FF = np.meshgrid(hg, fg)
    dHH, dFF = KHOURY.rhs(0, np.array([HH, FF]))
    plane.contour(HH, FF, dHH, [0], colors="#0072B2", linewidths=1.4)
    plane.contour(HH, FF, dFF, [0], colors="#E69F00", linewidths=1.4)
    plane.plot([], [], color="#0072B2", label="hive-worker nullcline")
    plane.plot([], [], color="#E69F00", label="forager nullcline")
    starts = ([8500, 0], [1500, 4500], [500, 200], [8500, 4500])
    for start in starts:
        path = reference(
            KHOURY.rhs, (0, 600), np.asarray(start, float), t_eval=np.linspace(0, 600, 1500)
        ).y
        plane.plot(*path, color=".25", lw=1.0)
        plane.plot(*start, "o", color=".25", ms=3)
    plane.plot(
        *khoury_eq,
        "o",
        color="black",
        ms=7,
        zorder=5,
        label=f"stable node ({khoury_eq.sum():,.0f} adults)",
    )
    plane.set(
        xlim=(0, hmax),
        ylim=(0, fmax),
        xlabel="Hive workers $H$",
        ylabel="Foragers $F$",
        title=f"(a) Phase plane, $m$ = {KHOURY.m} per day",
    )
    plane.xaxis.set_major_formatter(THOUSANDS)
    plane.yaxis.set_major_formatter(THOUSANDS)
    plane.legend(fontsize=7.5, loc="upper right", frameon=True, framealpha=0.9)
    t = np.linspace(0, 365, 800)
    run = reference(KHOURY.rhs, (0, t[-1]), np.array([9000.0, 0.0]), t_eval=t)
    series.plot(t, run.y[0], color="#0072B2", label="hive workers $H$")
    series.plot(t, run.y[1], color="#E69F00", label="foragers $F$")
    series.plot(t, run.y.sum(0), color="black", lw=1.8, label="adults $N$")
    series.axhline(khoury_eq.sum(), color=".5", ls=":", lw=1)
    series.annotate(
        "fast: ~1 day\n(proportions settle)",
        (6, run.y[1][16]),
        (60, 6500),
        fontsize=7.8,
        arrowprops=dict(arrowstyle="->", color=".4"),
    )
    series.text(
        200, khoury_eq.sum() - 1300, "slow: ~70 days\n(whole colony shrinks)", fontsize=7.8, color=".3"
    )
    series.set(
        xlabel="Day", ylabel="Bees", title="(b) A new colony of 9,000 hive workers", ylim=(0, 10000)
    )
    series.yaxis.set_major_formatter(THOUSANDS)
    series.legend(fontsize=7.5, frameon=False, loc="upper right")
    m_c = KHOURY.m_crit()
    mortality = np.linspace(0.12, 0.43, 300)
    population = np.array(
        [p.sum() if (p := KHOURY.with_(m=m).equilibrium()) is not None else np.nan for m in mortality]
    )
    branch.plot(mortality, population, color="#0072B2", lw=2, label="colony equilibrium (stable)")
    branch.plot(
        [mortality[0], m_c], [0, 0], color=".35", ls="--", lw=1.5, label="extinction (unstable)"
    )
    branch.plot([m_c, mortality[-1]], [0, 0], color=".35", lw=2, label="extinction (stable)")
    branch.plot(m_c, 0, "o", color="black", ms=6, zorder=4)
    branch.annotate(
        f"transcritical point\n$m_c$ = {m_c:.3f} per day",
        (m_c, 0),
        (0.33, 12000),
        arrowprops=dict(arrowstyle="->", color=".3"),
        fontsize=8,
        ha="center",
    )
    branch.plot(KHOURY.m, khoury_eq.sum(), "o", mfc="white", mec="#0072B2", ms=6)
    branch.set(
        xlabel="Forager death rate $m$ (per day)",
        ylabel="Equilibrium adults $N^*$",
        ylim=(-1500, 36000),
        title="(c) Extinction threshold",
    )
    branch.yaxis.set_major_formatter(THOUSANDS)
    branch.legend(fontsize=7.5, frameon=False)
    return fig


show_figure(khoury_story(), "khoury")
print(
    f"Critical mortality {KHOURY.m_crit():.6f}/day · positive equilibrium {khoury_eq.sum():,.2f} adults"
)
print("Equilibrium eigenvalues", khoury_eigs, "· scaled trace max difference", khoury_scale_error)


# Booton branches and ramp
BOOTON = Booton()
booton_family = lambda mu: lambda state: BOOTON.rhs(0, state, mu)
booton_stable = equilibrium(booton_family(150), [21000, 8000])
booton_saddle = equilibrium(booton_family(150), [3000, 1000])
fold_state = fold(booton_family, [11000, 4200, 287])
mus = np.linspace(0, fold_state[2] - 0.05, 400)
upper = np.asarray([state for _, state in continue_branch(booton_family, mus, [27000, 10000])])
lower = np.asarray(
    [state for _, state in continue_branch(booton_family, mus[:0:-1], fold_state[:2] - [300, 100])]
)[::-1]
timescale = [eig_summary(booton_family(mu), state)[2] for mu, state in zip(mus, upper)]
csd_exponent = float(
    np.polyfit(np.log(fold_state[2] - mus[-60:]), np.log(1 / np.asarray(timescale[-60:])), 1)[0]
)
ramp_duration = 6000.0
ramp_stress = lambda t: 400 * (t if t < ramp_duration else 2 * ramp_duration - t) / ramp_duration
ramp = reference(
    lambda t, state: BOOTON.rhs(t, state, ramp_stress(t)),
    (0, 2 * ramp_duration),
    upper[0],
    t_eval=np.linspace(0, 2 * ramp_duration, 4000),
    rtol=1e-9,
    atol=1e-6,
)


# Booton phase portrait
def booton_portrait(mu):
    fig, (ax, branch) = plt.subplots(1, 2, figsize=(10, 4.1))
    H, F = np.meshgrid(np.linspace(1.0, 30000, 42), np.linspace(1.0, 13000, 36))
    U, V = BOOTON.rhs(0, np.array([H, F]), mu)
    ax.streamplot(H, F, U, V, color=".78", density=0.7, linewidth=0.6)
    ax.contour(H, F, U, levels=[0], colors=["#0072B2"], linewidths=1.5)
    ax.contour(H, F, V, levels=[0], colors=["#E69F00"], linewidths=1.5)
    ax.plot([], [], color="#0072B2", label="dH/dt = 0")
    ax.plot([], [], color="#E69F00", label="dF/dt = 0")
    if mu < fold_state[2]:
        stable = equilibrium(booton_family(mu), upper[np.argmin(abs(mus - mu))])
        ax.plot(*stable, "ko", label="Stable")
        if mu > 0:
            saddle = equilibrium(booton_family(mu), lower[np.argmin(abs(mus[1:] - mu))])
            eigenvalues, vectors = np.linalg.eig(jacobian(booton_family(mu), saddle))
            tangent = vectors[:, np.argmin(eigenvalues.real)].real

            def leave(t, y):
                return min(y[0], y[1], 50000 - y.sum())

            leave.terminal = True
            ax.plot(*saddle, "o", mfc="white", mec="black", label="Saddle")
            for sign in (-1, 1):
                manifold = reference(
                    lambda t, y: -BOOTON.rhs(t, y, mu),
                    (0, 400),
                    saddle + sign * 5 * tangent,
                    rtol=1e-8,
                    atol=1e-6,
                    events=leave,
                )
                ax.plot(*manifold.y, color="#CC79A7", lw=2, label="Separatrix" if sign < 0 else None)
    ax.plot(0, 0, "ko", mfc="none" if mu == 0 else "black")
    ax.set(xlim=(0, 30000), ylim=(0, 13000), xlabel="Hive workers H (bees)", ylabel="Foragers F (bees)")
    ax.legend(fontsize=8, loc="upper left")
    branch.plot(mus, upper.sum(1), label="Stable")
    branch.plot(mus[1:], lower.sum(1), "--", label="Saddle")
    branch.axhline(0, color=".35", label="Extinction")
    branch.axvline(mu, color="#CC79A7", lw=1.5)
    branch.plot(fold_state[2], sum(fold_state[:2]), "ko", label="Fold")
    branch.set(xlim=(0, 350), xlabel="Stress μ (bees/day)", ylabel="Equilibrium adults (bees)")
    branch.legend(fontsize=8)
    return fig


def booton_story(mu=150):
    fig, (ax, branch, recover) = plt.subplots(
        1, 3, figsize=(13, 3.9), layout="constrained", gridspec_kw=dict(width_ratios=[1.15, 1.15, 0.8])
    )
    stable = equilibrium(booton_family(mu), upper[np.argmin(abs(mus - mu))])
    saddle = equilibrium(booton_family(mu), lower[np.argmin(abs(mus[1:] - mu))])
    eigenvalues, vectors = np.linalg.eig(jacobian(booton_family(mu), saddle))
    tangent = vectors[:, np.argmin(eigenvalues.real)].real

    def leave(t, y):
        return min(y[0], y[1], 60000 - y.sum())

    leave.terminal = True
    arms = []
    for sign in (-1, 1):
        arm = reference(
            lambda t, y: -BOOTON.rhs(t, y, mu),
            (0, 400),
            saddle + sign * 5 * tangent,
            rtol=1e-8,
            atol=1e-6,
            events=leave,
        ).y
        arms.append(arm)
    # order the separatrix from its low end (axis) through the saddle to the far end
    low, high = sorted(arms, key=lambda a: a[0, -1] + a[1, -1])
    sep = np.hstack([low[:, ::-1], saddle[:, None], high])
    hmax, fmax = 30000, 13000
    sep = sep[:, (sep[0] <= hmax * 1.5) & (sep[1] <= fmax * 1.5)]
    # extinction basin: region between the axes and the separatrix
    poly_x = np.r_[0, sep[0], sep[0, -1], 0]
    poly_y = np.r_[sep[1, 0], sep[1], 0, 0]
    ax.fill(
        np.r_[0, hmax * 2, hmax * 2, 0],
        np.r_[0, 0, fmax * 2, fmax * 2],
        color="#56B4E9",
        alpha=0.15,
        lw=0,
    )
    ax.fill(poly_x, poly_y, color="#D55E00", alpha=0.18, lw=0)
    H, F = np.meshgrid(np.linspace(1.0, hmax, 42), np.linspace(1.0, fmax, 36))
    U, V = BOOTON.rhs(0, np.array([H, F]), mu)
    ax.streamplot(H, F, U, V, color=".8", density=0.6, linewidth=0.5, arrowsize=0.7)
    ax.plot(*sep, color="#CC79A7", lw=2, label="Separatrix (basin boundary)")
    # two colonies that start either side of the separatrix
    order = np.argsort(sep[0])
    h0 = 900.0
    f_sep = np.interp(h0, sep[0][order], sep[1][order])
    for factor, color, text, where in (
        (0.55, "#D55E00", "dies out", (3500, 5200)),
        (1.45, "#0072B2", "recovers", (2500, 9000)),
    ):
        start = np.array([h0, f_sep * factor])
        run = reference(
            lambda t, y: BOOTON.rhs(t, y, mu),
            (0, 900),
            start,
            rtol=1e-8,
            atol=1e-6,
            t_eval=np.linspace(0, 900, 4000),
        )
        ax.plot(*run.y, color=color, lw=1.8)
        ax.plot(*start, "o", color=color, ms=5)
        k = np.argmin(abs(np.hypot(*(run.y - start[:, None])) - 2500))
        ax.annotate(
            "", run.y[:, k + 5], run.y[:, k], arrowprops=dict(arrowstyle="-|>", color=color, lw=1.5)
        )
        ax.annotate(
            f"{start.sum():,.0f} adults:\n{text}",
            start,
            where,
            fontsize=8,
            color=color,
            arrowprops=dict(arrowstyle="-", color=color, lw=0.6),
        )
    ax.plot(*stable, "o", color="black", ms=7, label="Stable colony")
    ax.plot(*saddle, "o", mfc="white", mec="black", ms=7, label="Saddle")
    ax.plot(0, 0, "o", color="black", ms=7, clip_on=False)
    ax.text(600, 400, "extinction", fontsize=8)
    ax.set(
        xlim=(0, hmax),
        ylim=(0, fmax),
        xlabel="Hive workers $H$",
        ylabel="Foragers $F$",
        title=f"(a) Two basins at μ = {mu} bees/day",
    )
    ax.legend(fontsize=7.5, loc="upper left", framealpha=0.9)
    # (b) branches and hysteresis loop
    branch.plot(mus, upper.sum(1), color="#0072B2", lw=2, label="Stable colony")
    branch.plot(mus[1:], lower.sum(1), "--", color="#0072B2", lw=1.4, label="Saddle (threshold)")
    branch.plot([0, 400], [0, 0], color="black", lw=2, label="Extinction (stable)")
    branch.plot(fold_state[2], sum(fold_state[:2]), "o", color="black", ms=6)
    branch.annotate(
        f"fold\nμ = {fold_state[2]:.1f}",
        (fold_state[2], sum(fold_state[:2])),
        (330, 21000),
        fontsize=8.5,
        arrowprops=dict(arrowstyle="->", color=".3"),
    )
    s = np.array([ramp_stress(t) for t in ramp.t])
    n = ramp.y.sum(0)
    up = ramp.t <= ramp_duration
    branch.plot(s[up], n[up], color="#E69F00", lw=1.4, label="Slow ramp up, then down")
    branch.plot(s[~up], n[~up] + 900, color="#E69F00", lw=1.4)
    branch.annotate(
        "", (230, 26500), (150, 31500), arrowprops=dict(arrowstyle="-|>", color="#E69F00", lw=1.4)
    )
    branch.annotate(
        "", (120, 900), (260, 900), arrowprops=dict(arrowstyle="-|>", color="#E69F00", lw=1.4)
    )
    branch.text(235, 1700, "stress removed: no recovery", fontsize=8, color="#B07800", ha="center")
    branch.set(
        xlim=(0, 400),
        ylim=(-1500, 40000),
        xlabel="Stress μ (bees/day)",
        ylabel="Adults $N$",
        title="(b) Fold and hysteresis",
    )
    branch.legend(fontsize=7.5, loc="upper right", framealpha=0.9)
    # (c) critical slowing down
    recover.semilogy(mus, timescale, color="#0072B2", lw=2)
    recover.axvline(fold_state[2], color=".5", ls=":")
    recover.set(
        xlabel="Stress μ (bees/day)",
        ylabel="Recovery time (days)",
        xlim=(0, 300),
        title="(c) Slowing down near the fold",
    )
    for a in (ax, branch):
        a.yaxis.set_major_formatter(THOUSANDS)
    ax.xaxis.set_major_formatter(THOUSANDS)
    return fig


# Vary stress in the phase portrait.
if SHOW_WIDGETS and widgets is not None:
    widget_panel(booton_portrait, dict(mu=slider(0, 350, 1, 150, "Stress", integer=True)))


show_figure(booton_story(150), "booton_phase")


# Piecewise integration and exposure


@dataclass(frozen=True)
class Exposure:
    onset: float
    duration: float
    exposure: float
    mechanism: str = "mortality"
    recruitment_factor: float = 0.0
    density_scale: float = 0.0

    def __post_init__(self):
        if self.duration <= 0 or self.exposure < 0:
            raise ValueError("positive duration and nonnegative exposure required")
        if self.mechanism not in ("mortality", "recruitment"):
            raise ValueError("unknown mechanism")

    def rate(self, t):
        return self.exposure / self.duration if self.onset <= t < self.onset + self.duration else 0.0

    def rhs(self, base):
        def fun(t, z):
            y = z[:2]
            n = y.sum()
            prescribed = self.rate(t)
            rate = prescribed * (
                self.density_scale / (self.density_scale + n) if self.density_scale else 1.0
            )
            dy = base.rhs(t, y).copy()
            if self.mechanism == "mortality":
                loss = rate * y[1]
                dy[1] -= loss
            else:
                reduction = rate * self.recruitment_factor
                if reduction > base.laying(t) + 1e-7:
                    raise ValueError("matched recruitment reduction exceeds available laying")
                loss = reduction * n / (base.w + n)
                dy[0] -= loss
            return np.r_[dy, prescribed, rate, loss]

        return fun


# Annual fold shooting


def annual_fold(eps, mu_guess):
    """Shooting solve: P(y,mu)=y and det(D_y P-I)=0 at fixed forcing phase.

    This is distinct from a finite-horizon collapse threshold. The monodromy
    matrix is integrated from the variational equation over exactly one year.
    """
    near = Booton(eps=eps, psi=172, mu=0.98 * mu_guess)
    warm = solve_ivp(
        near.rhs, (172, 172 + 30 * 365), [27000, 10000], method="Radau", rtol=1e-9, atol=1e-7
    )
    if not warm.success:
        raise RuntimeError(warm.message)

    def shoot(z, details=False):
        p = Booton(eps=eps, psi=172, mu=z[2])

        def rhs(t, u):
            J = jacobian(lambda y: p.rhs(t, y), u[:2])
            return np.r_[p.rhs(t, u[:2]), (J @ u[2:].reshape(2, 2)).ravel()]

        sol = solve_ivp(
            rhs,
            (172, 537),
            np.r_[z[:2] * 10000, np.eye(2).ravel()],
            method="DOP853",
            rtol=2e-9,
            atol=1e-9,
        )
        if not sol.success:
            raise RuntimeError(sol.message)
        final = sol.y[:2, -1]
        matrix = sol.y[2:, -1].reshape(2, 2)
        residual = np.r_[final / 10000 - z[:2], np.linalg.det(matrix - np.eye(2))]
        return (residual, final, matrix) if details else residual

    guess = np.r_[warm.y[:, -1] / 10000, mu_guess]
    fit = root(shoot, guess, tol=1e-8)
    residual, state, matrix = shoot(fit.x, True)
    if np.max(abs(residual)) > 2e-6 or np.any(state <= 0):
        raise RuntimeError(f"annual fold shooting failed: {residual}")
    return dict(
        kind="verified",
        eps=eps,
        mu=float(fit.x[2]),
        state=state.tolist(),
        multipliers=np.linalg.eigvals(matrix).real.tolist(),
        residual=float(np.max(abs(residual))),
    )


# Seasonal fold and phase-dependent exposure
seasonal_fold = annual_fold(0.6, 131.72)
print(f"Annual fold at amplitude 0.6: {seasonal_fold['mu']:.5f} bees/day")


def run_timing(size):
    base = Booton(mu=0, eps=0.6, psi=172)
    orbit = bee_orbit(base)
    rows = []
    for phase, duration, hazard in product(
        range(0, 365, 15 if size == "full" else 60), (14, 90, 365), (0, 96)
    ):
        exposure = Exposure(phase, duration, hazard)
        end = phase + duration + 730
        state = np.r_[orbit(phase), 0.0, 0.0, 0.0]
        run = integrate(exposure.rhs(base), state, (phase, end), cuts=(phase + duration,), sample=1.0)
        rows.append(
            dict(
                phase=phase, duration=duration, hazard=hazard, minimum=float(run["y"][:2].sum(0).min())
            )
        )
    return dict(rows=rows, durations=[14, 90, 365], followup_after_exposure=730)


def plot_timing(result):
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for duration in result["durations"]:
        group = [r for r in result["rows"] if r["duration"] == duration and r["hazard"]]
        ax.plot(
            [r["phase"] for r in group],
            [r["minimum"] for r in group],
            "o-",
            ms=3,
            label=f"{duration} day exposure",
        )
    ax.axhline(
        np.mean([r["minimum"] for r in result["rows"] if not r["hazard"]]),
        color=".45",
        ls=":",
        label="Unexposed control",
    )
    ax.set(
        xlabel="Exposure onset (calendar day)", ylabel="Minimum adults", title="Same integrated hazard"
    )
    ax.legend()
    show_figure(fig, "seasonal_timing")


# Seasonal laying: time series and the annual fold against the constant-laying fold
SEASONAL = Booton(eps=0.6, psi=172)


def strobe(mu, state, phase=172.0):
    sol = solve_ivp(
        lambda t, y: SEASONAL.rhs(t, y, mu),
        (phase, phase + YEAR),
        state,
        method="DOP853",
        rtol=1e-10,
        atol=1e-8,
    )
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol.y[:, -1]


def annual_minimum(mu, state, phase=172.0):
    sol = solve_ivp(
        lambda t, y: SEASONAL.rhs(t, y, mu),
        (phase, phase + YEAR),
        state,
        method="DOP853",
        rtol=1e-10,
        atol=1e-8,
        t_eval=np.linspace(phase, phase + YEAR, 731),
    )
    return float(sol.y.sum(0).min())


def annual_cycle(mu, guess):
    """Fixed point of the stroboscopic map on day 172 (peak laying capacity), by Newton shooting."""

    def residual(z):
        if not np.all(np.isfinite(z)) or np.max(abs(z - np.log(guess))) > 3:
            raise ValueError("shooting iterate left the neighbourhood of the guess")
        return strobe(mu, np.exp(z)) / np.exp(z) - 1

    try:
        fit = root(residual, np.log(guess), tol=1e-11)
    except ValueError:
        return None
    state = np.exp(fit.x)
    if not fit.success or np.max(abs(strobe(mu, state) - state)) > 1e-3 * state.sum():
        return None
    eps = 1e-6
    D = np.column_stack(
        [
            (strobe(mu, state + eps * state.sum() * e) - strobe(mu, state - eps * state.sum() * e))
            / (2 * eps * state.sum())
            for e in np.eye(2)
        ]
    )
    return state, max(abs(np.linalg.eigvals(D)))


def seasonal_branches():
    fold_mu, fold_y = seasonal_fold["mu"], np.asarray(seasonal_fold["state"])
    upper_mu = np.r_[np.linspace(0, fold_mu - 2, 24), fold_mu - np.geomspace(1.5, 0.02, 8)]
    stable, guess = [], np.array([27000.0, 10000.0])
    for mu in upper_mu:
        out = annual_cycle(mu, guess)
        if out is None:
            continue
        guess = out[0]
        stable.append((mu, annual_minimum(mu, out[0]), out[1]))
    return dict(fold_mu=fold_mu, fold_N=annual_minimum(fold_mu, fold_y), stable=stable)


def seasonal_story(branches):
    fig, (series, diagram) = plt.subplots(
        1, 2, figsize=(12.5, 3.9), layout="constrained", gridspec_kw=dict(width_ratios=[1.25, 1])
    )
    days = np.linspace(0, 3 * YEAR, 2000)
    start = bee_orbit(SEASONAL.with_(mu=0))(0)
    cases = (
        (Booton(mu=100), "constant laying, stress 100", "#888888", ":"),
        (Booton(mu=200), "constant laying, stress 200", "#555555", "--"),
        (SEASONAL.with_(mu=100), "seasonal laying, stress 100", "#0072B2", "-"),
        (SEASONAL.with_(mu=200), "seasonal laying, stress 200", "#D55E00", "-"),
    )
    for params, label, color, ls in cases:

        def floor(t, y):
            return y.sum() - 50

        floor.terminal = True
        run = solve_ivp(
            params.rhs,
            (0, days[-1]),
            start,
            method="Radau",
            rtol=1e-8,
            atol=1e-6,
            t_eval=days,
            events=floor,
        )
        series.plot(run.t, run.y.sum(0), color=color, ls=ls, lw=1.6, label=label)
        if run.t_events[0].size:
            series.plot(run.t[-1], 0, "X", color=color, ms=8)
    for year in range(3):
        series.axvspan(year * YEAR + 288, year * YEAR + 365 + 105, color="#dfe8f1", alpha=0.6, lw=0)
    series.text(288 + 90, 76000, "winter", fontsize=8, color=".35", ha="center")
    series.set(
        xlim=(0, days[-1]),
        ylim=(0, 80000),
        xlabel="Day (1 January = 0)",
        ylabel="Adults $N$",
        title="(a) The same stress, with and without a laying season",
    )
    series.yaxis.set_major_formatter(THOUSANDS)
    series.legend(fontsize=7.5, frameon=False, loc="upper right", ncols=2)
    # constant-laying equilibria (from Stage 2) and seasonal annual cycles
    diagram.plot(mus, upper.sum(1), color=".45", lw=1.6, label="constant laying: stable equilibrium")
    diagram.plot(mus[1:], lower.sum(1), color=".45", lw=1.2, ls="--", label="constant laying: saddle")
    s = np.array(branches["stable"])
    diagram.plot(fold_state[2], fold_state[:2].sum(), "o", color=".3", ms=6)
    diagram.plot(branches["fold_mu"], branches["fold_N"], "o", color="#0072B2", ms=6)
    diagram.annotate(
        f"seasonal fold\n$\\mu$ = {branches['fold_mu']:.1f}",
        (branches["fold_mu"], branches["fold_N"]),
        (25, 21000),
        fontsize=8,
        arrowprops=dict(arrowstyle="->", color=".3"),
    )
    diagram.annotate(
        f"constant-laying fold\n$\\mu$ = {fold_state[2]:.1f}",
        (fold_state[2], fold_state[:2].sum()),
        (205, 23000),
        fontsize=8,
        arrowprops=dict(arrowstyle="->", color=".3"),
    )
    diagram.axhline(0, color="black", lw=1.5)
    diagram.set(
        xlim=(0, 300),
        ylim=(-1000, 42000),
        xlabel="Stress $\\mu$ (bees/day)",
        ylabel="Smallest colony over the year",
        title="(b) Seasonal laying halves the tolerable stress",
    )
    diagram.yaxis.set_major_formatter(THOUSANDS)
    diagram.legend(fontsize=7.5, frameon=False, loc="upper right")
    return fig


seasonal_cycles = seasonal_branches()
print(f"Seasonal branch: {len(seasonal_cycles['stable'])} stable annual cycles up to the fold")
show_figure(seasonal_story(seasonal_cycles), "seasonal_fold")


timing = cache_result("timing", RUN_HEAVY, run_timing)
plot_timing(timing)


LENGTHS = (128, 155.5, 183)



OUTCOMES = ("no_dip", "dip_recovered", "dip_alive_unrecovered", "collapsed")
OUTCOME_COLORS = ("#56B4E9", "#009E73", "#E69F00", "#222222")
POLICY_COLORS = {
    "untreated": "#555555",
    "soft": "#56B4E9",
    "harsh": "#D55E00",
    "winter": "#0072B2",
    "late_aug": "#CC79A7",
    "split": "#E69F00",
    "adaptive": "#009E73",
    "fixed": "#0072B2",
}

# Report vocabulary: every figure uses these names and colours.
FAMILY_COLORS = {"triggered": "#009E73", "suppression": "#0072B2", "protection": "#D55E00"}
POLICY_LABELS = {
    "untreated": "No treatment",
    "soft": "Phoretic-only treatment, day 180",
    "harsh": "Summer cap-penetrating treatment, day 180",
    "winter": "Winter treatment, day 20",
    "late_aug": "Phoretic-only treatment, day 235",
    "split": "Treatments on days 20 and 235",
    "adaptive": "Monitor and treat, no limit",
}
OUTCOME_LABELS = {
    "no_dip": "No dip",
    "dip_recovered": "Dip, recovered",
    "dip_alive_unrecovered": "Dip, not recovered",
    "collapsed": "Collapsed",
}
HARM_TITLES = {
    "ratio": "Ratio harm",
    "mass_phoretic": "Phoretic mass harm",
    "mass_action": "Mass-action harm",
}
HARM_COLORS = {"ratio": "#0072B2", "mass_phoretic": "#E69F00", "mass_action": "#009E73"}


critical_size = BASE.invasion_threshold()
print(f"Growth changes sign at {critical_size:,.2f} adults.")
for adult_count in (9_400, 25_000):
    growth_rate = np.linalg.eigvals(BASE.matrix(adult_count)).real.max()
    print(f"{adult_count:,} adults: daily mite growth rate {growth_rate:.3f}")


def simulate(model, y0, span, sample=1.0, treatments=(), rtol=1e-8, atol=1e-7, method="Radau"):
    """Integrate piecewise at all seasonal switches and treatment pulses.

    treatments: (day, phoretic kill fraction, reproductive kill, bee loss).
    Stop at the first N=1000 downward crossing. No post-collapse extrapolation.
    Samples at a pulse use the post-treatment state; event time is separate.
    """
    t0, end = map(float, span)
    if end <= t0 or sample <= 0:
        raise ValueError("span must increase and sample must be positive")
    y = np.asarray(y0, float).copy()
    if y.shape != (4,) or np.any(y < 0) or not np.all(np.isfinite(y)):
        raise ValueError("initial state must be four finite nonnegative counts")
    if y[:2].sum() <= 1000:
        return dict(t=np.array([t0]), y=y[:, None], collapse=t0, nfev=0)
    pulses = {float(x[0]): x[1:] for x in treatments if t0 <= x[0] <= end}
    for pulse in pulses.values():
        if len(pulse) != 3 or not all(0 <= z <= 1 for z in pulse):
            raise ValueError("treatment fractions must be in [0,1]")
    cuts = {t0, end, *pulses}
    for year in range(int(t0 // 365) - 1, int(end // 365) + 2):
        switches = [model.winter_end, model.winter_start] if model.seasonal else []
        if model.laying_shape == "quarters":
            switches += [0, 91.25, 182.5, 273.75]
        cuts.update(year * 365 + d for d in switches if t0 < year * 365 + d < end)
    cuts = sorted(cuts)
    grid = np.arange(t0, end + sample * 1e-6, sample)
    times, states, collapse, nfev = [], [], None, 0

    def event(t, z):
        return z[0] + z[1] - 1000

    event.terminal, event.direction = True, -1

    for a, b in zip(cuts[:-1], cuts[1:]):
        if a in pulses:
            p, r, loss = pulses[a]
            if not all(0 <= z <= 1 for z in (p, r, loss)):
                raise ValueError("treatment fractions must be in [0,1]")
            y *= [1 - loss, 1 - loss, 1 - p, 1 - r]
        if y[:2].sum() <= 1000:
            collapse = a
            times.append(a)
            states.append(y.copy())
            break
        # Evaluate each smooth piece on its own side of the discontinuity.
        fun = lambda t, z: model.rhs(min(max(t, np.nextafter(a, b)), np.nextafter(b, a)), z)
        sol = solve_ivp(
            fun, (a, b), y, method=method, rtol=rtol, atol=atol, dense_output=True, events=event
        )
        if not sol.success:
            raise RuntimeError(sol.message)
        nfev += sol.nfev
        stop = sol.t[-1]
        tt = grid[(grid >= a) & (grid < b) & (grid <= stop)]
        times.extend(tt)
        if tt.size:
            states.extend(sol.sol(tt).T)
        y = sol.y[:, -1]
        if sol.t_events[0].size:
            collapse = float(stop)
            times.append(stop)
            states.append(y.copy())
            break
    if collapse is None:
        if end in pulses:
            p, r, loss = pulses[end]
            y *= [1 - loss, 1 - loss, 1 - p, 1 - r]
            if y[:2].sum() <= 1000:
                collapse = end
        times.append(end)
        states.append(y)
    return dict(t=np.asarray(times), y=np.asarray(states).T, collapse=collapse, nfev=nfev)


# One untreated infestation on the seasonal colony: bees, phoretic and brood mites
def seasonal_infestation(load=0.05, years=3, coupling="ratio"):
    model = with_brood_length(BASE.with_(coupling=coupling), 183)
    orbit = bee_orbit(model.bees)
    start = 0.0
    initial = initial_state(orbit(start), load, model, model.brood(start))
    run = integrate(
        model.rhs,
        initial,
        (start, start + years * YEAR),
        cuts=seasonal_cuts(model, start, start + years * YEAR),
        method="LSODA",
        rtol=1e-8,
        sample=1.0,
        floor=1.0,
    )
    healthy_t = np.arange(start, start + years * YEAR)
    healthy = np.array([orbit(t) for t in healthy_t]).T
    fig, (bees, mites) = plt.subplots(
        2,
        1,
        figsize=(10, 5.4),
        sharex=True,
        layout="constrained",
        gridspec_kw=dict(height_ratios=[1.1, 1]),
    )
    for ax in (bees, mites):
        for year in range(years):
            ax.axvspan(
                year * YEAR + model.winter_end,
                year * YEAR + model.winter_start,
                color="#f3ead7",
                alpha=0.7,
                lw=0,
            )
    bees.plot(healthy_t, healthy.sum(0), color=".6", lw=1.2, ls="--", label="mite-free cycle: adults")
    bees.plot(run["t"], run["y"][0], color="#0072B2", lw=1.4, label="hive workers $H$")
    bees.plot(run["t"], run["y"][1], color="#E69F00", lw=1.4, label="foragers $F$")
    bees.plot(run["t"], run["y"][:2].sum(0), color="black", lw=1.8, label="adults $N$")
    bees.axhline(1000, color=".4", ls=":", lw=1)
    bees.text(5, 2500, "1,000 adults", fontsize=7.8, color=".35")
    bees.text(model.winter_end + 91, 76000, "brood season", fontsize=8, color="#8c6d31", ha="center")
    bees.set(
        ylabel="Bees",
        ylim=(0, 82000),
        title=f"Untreated colony seeded with {load} phoretic mites per 100 adults on 1 January",
    )
    bees.yaxis.set_major_formatter(THOUSANDS)
    bees.legend(fontsize=7.8, frameon=False, ncols=4, loc="upper right", bbox_to_anchor=(1, 0.93))
    keep = run["y"][2] > 0.1
    mites.semilogy(
        run["t"][keep], run["y"][2][keep], color="#D55E00", lw=1.5, label="phoretic mites $V_P$"
    )
    keep = run["y"][3] > 0.1
    mites.semilogy(
        run["t"][keep], run["y"][3][keep], color="#7B3294", lw=1.5, label="brood mites $V_R$"
    )
    mites.set(
        xlabel="Day (1 January = 0)", ylabel="Mites", ylim=(1, 3e5), xlim=(start, start + years * YEAR)
    )
    mites.legend(fontsize=7.8, frameon=False, loc="upper left")
    end = run["floor_time"]
    if end is not None:
        bees.plot(end, 0, "X", color="black", ms=8)
    return fig, run


stage5_fig, stage5_run = seasonal_infestation()
print(f"Seeded colony reaches the one-adult floor on day {stage5_run['floor_time']}")
show_figure(stage5_fig, "seasonal_infestation")


# Harm explorer
def harm_response(coupling, coefficient):
    model = with_brood_length(BASE.with_(c=coefficient, coupling=coupling), 183)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
    for size, label, color in (
        (0.25, "Quarter healthy size", "#E69F00"),
        (1.0, "Healthy size", "#0072B2"),
    ):
        initial = initial_state(bee_orbit(model.bees)(125) * size, 0.5, model, model.brood(125))
        trace = integrate(
            model.rhs,
            initial,
            (125, 490),
            cuts=seasonal_cuts(model, 125, 490),
            method="LSODA",
            rtol=1e-7,
            sample=2.0,
            floor=1.0,
        )
        axes[0].plot(trace["t"], trace["y"][:2].sum(0), label=label, color=color)
        axes[1].plot(trace["t"], infestation(trace["y"]), label=label, color=color)
    axes[0].axhline(1000, color=".45", ls=":")
    axes[0].set(xlabel="Calendar day", ylabel="Adults (bees)")
    axes[1].set(xlabel="Calendar day", ylabel="Phoretic mites / 100 adults", yscale="log")
    axes[0].legend()
    fig.suptitle(f"{coupling.replace('_', ' ').title()} harm · c = {coefficient:g}")
    return fig


# Compare the harm laws at different strengths.
if SHOW_WIDGETS and widgets is not None:
    widget_panel(
        harm_response,
        dict(
            coupling=widgets.Dropdown(options=list(COUPLINGS), description="Harm form"),
            coefficient=slider(0, 3, 0.005, BASE.c, "Harm c"),
        ),
    )


show_figure(harm_response("ratio", BASE.c), "mite_harm")
