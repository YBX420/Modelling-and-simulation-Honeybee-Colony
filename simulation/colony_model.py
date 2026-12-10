"""Population equations, seasonal integration and treatment rules used throughout the study.

Time is measured in days. The coupled state contains hive workers, foragers,
phoretic mites and brood mites, in that order.
"""
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, root


TINY = 1e-12


YEAR = 365


def khoury_rhs(t, y, params):
    H, F = y[0], y[1]
    N = H + F
    R = params.alpha - params.sigma * F / np.maximum(N, TINY)
    return np.array([params.L * N / (params.w + N) - H * R, H * R - params.m * F])


@dataclass(frozen=True)
class Khoury:
    L: float = 2000.0  # max eclosion rate, bees/day
    w: float = 27000.0  # colony size at half-max eclosion, bees
    alpha: float = 0.25  # max hive->forager recruitment, 1/day
    sigma: float = 0.75  # social inhibition, 1/day
    m: float = 0.24  # forager death rate, 1/day

    def with_(self, **kw):
        return replace(self, **kw)

    def rhs(self, t, y):
        return khoury_rhs(t, y, self)

    # --- closed forms (equilibrium branch)
    def forager_fraction_eq(self):
        """q = F*/N* solving sigma q^2 - (alpha+sigma+m) q + alpha = 0, q in (0,1)."""
        a, s, m = self.alpha, self.sigma, self.m
        b = a + s + m
        return 2 * a / (b + np.sqrt(b * b - 4 * s * a))

    def equilibrium(self):
        q = self.forager_fraction_eq()
        N = self.L / (self.m * q) - self.w
        return None if N <= 0 else np.array([N * (1 - q), N * q])

    def m_crit(self):
        """N* -> 0 when m q = L/w. Eliminating m gives a quadratic in q."""
        a, s, z = self.alpha, self.sigma, self.L / self.w
        # (1-q)(a - s q) = z  ->  s q^2 - (a+s) q + (a - z) = 0, smaller root
        b = a + s
        q = (b - np.sqrt(b * b - 4 * s * (a - z))) / (2 * s)
        return z / q

    def nondimensional(self):
        """lambda = L/(alpha w), s = sigma/alpha, mu = m/alpha."""
        return dict(
            lam=self.L / (self.alpha * self.w),
            s=self.sigma / self.alpha,
            mu=self.m / self.alpha,
            T_recruit=1 / self.alpha,
            T_fill=self.w / self.L,
        )


def reference(f, t_span, y0, t_eval=None, rtol=1e-11, atol=1e-8, events=None):
    sol = solve_ivp(
        f,
        t_span,
        y0,
        method="Radau",
        rtol=rtol,
        atol=atol,
        t_eval=t_eval,
        dense_output=True,
        events=events,
    )
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol


def booton_rhs(t, y, params, mu=None):
    mu = params.mu if mu is None else mu
    H, F = y[0], y[1]
    N = H + F
    R = params.alpha - params.sigma * F / (params.k + N)
    S = mu / (params.phi + N)
    return np.array(
        [
            params.laying(t) * N / (params.w + N) - H * R - S * H - params.gamma * N * H,
            H * R - params.m * F - S * F,
        ]
    )


@dataclass(frozen=True)
class Booton:
    L: float = 2000.0  # U: capacity; seasonal mean L_0, not peak; scan in sensitivity_ranges.json
    w: float = 27000.0  # U: selected model half-saturation, not an empirical estimate
    alpha: float = 0.25  # U: biologically motivated choice, not measured transition hazard
    sigma: float = 0.75  # U: chosen social-inhibition slope
    m: float = 0.1  # R: chosen-small reference; evidence-conversion interval is separate
    k: float = 0.1  # U: arbitrary low-population offset
    phi: float = 0.402  # I in mite screen: mu=0
    gamma: float = 1e-7  # U: chosen-small H-only density loss; exploration includes zero
    mu: float = 150.0  # stress (renamed mu_s in the report to avoid clash with m/alpha)
    eps: float = 0.0  # U: relative seasonal amplitude; reference 0.6 when enabled
    psi: float = 0.0  # U: peak eclosion-capacity day (Jan 1 = 0)

    def with_(self, **kw):
        return replace(self, **kw)

    def laying(self, t):
        if self.eps == 0.0:
            return self.L
        return self.L * (1 + self.eps * np.cos(2 * np.pi * (t - self.psi) / 365.0))

    def rhs(self, t, y, mu=None):
        return booton_rhs(t, y, self, mu)


def healthy_orbit(base=None):
    base = base or Booton(mu=0, eps=0.6, psi=172)
    s = solve_ivp(
        base.rhs,
        (0, 21 * 365),
        [27000.0, 10000.0],
        method="Radau",
        rtol=1e-10,
        atol=1e-8,
        dense_output=True,
    )
    if not s.success:
        raise RuntimeError(s.message)
    return lambda phase: s.sol(20 * 365 + np.asarray(phase) % 365)


def seasonal_cuts(model, start, end):
    offsets = []
    if model.seasonal:
        offsets += [model.winter_start, model.winter_end]
    if model.laying_shape == "quarters":
        offsets += [0, 91.25, 182.5, 273.75]
    return [
        365 * y + d
        for y in range(int(start // 365) - 1, int(end // 365) + 2)
        for d in offsets
        if start < 365 * y + d < end
    ]


def integrate(
    rhs,
    y0,
    span,
    cuts=(),
    pulses=(),
    method="DOP853",
    rtol=1e-8,
    sample=0.5,
    max_step=10.0,
    floor=0.001,
    trigger=None,
):
    """Return smooth pieces and both pulse sides; never bridge jumps by interpolation.

    Pulses are (time, phoretic kill, reproductive kill, adult loss). Duplicate
    times are rejected rather than silently overwritten. Auxiliary integrals
    in two-state exposure runs are not population states.
    """
    start, end = map(float, span)
    y = np.asarray(y0, float).copy()
    if end <= start or sample <= 0 or np.any(y < 0) or not np.all(np.isfinite(y)):
        raise ValueError("invalid span, sample or initial state")
    pulse_map = {}
    for t, p, r, loss in pulses:
        if t in pulse_map or not start <= t <= end or not all(0 <= v <= 1 for v in (p, r, loss)):
            raise ValueError("invalid or duplicate pulse")
        pulse_map[t] = (p, r, loss)
    boundaries = sorted({start, end, *[t for t in cuts if start < t < end], *pulse_map})
    pieces = []
    actions = []
    nfev = 0
    stopped = None

    def event(t, z):
        return z[0] + z[1] - floor

    event.terminal, event.direction = True, -1
    for i, a in enumerate(boundaries):
        fractions = pulse_map.get(a)
        if fractions is None and trigger is not None:
            fractions = trigger(a, y)
        if fractions is not None:
            before = y.copy()
            p, r, loss = fractions
            y *= np.array([1 - loss, 1 - loss, 1 - p, 1 - r])
            actions.append(
                dict(
                    day=a,
                    before=before.tolist(),
                    after=y.tolist(),
                    removed=(before - y).tolist(),
                    fractions=[p, r, loss],
                )
            )
        if y[:2].sum() <= floor:
            stopped = a
            break
        if a == end:
            break
        b = boundaries[i + 1]
        left, right = np.nextafter(a, b), np.nextafter(b, a)
        fun = lambda t, z: rhs(min(max(t, left), right), z)
        sol = solve_ivp(
            fun,
            (a, b),
            y,
            method=method,
            rtol=rtol,
            atol=rtol * 0.1,
            max_step=max_step,
            dense_output=True,
            events=event,
        )
        if not sol.success:
            raise RuntimeError(sol.message)
        nfev += sol.nfev
        pieces.append((a, float(sol.t[-1]), sol.sol))
        y = sol.y[:, -1]
        if sol.t_events[0].size:
            stopped = float(sol.t[-1])
            break
    times = []
    states = []
    for a, b, f in pieces:
        grid = np.unique(np.r_[np.arange(a, b, sample), b])
        times.append(grid)
        states.append(f(grid))
    # Both sides of a jump are retained. Sort is stable at equal times.
    for action in actions:
        times.append(np.array([action["day"]]))
        states.append(np.asarray(action["after"])[:, None])
    if not times:
        times = [np.array([start])]
        states = [y[:, None]]
    times, states = np.concatenate(times), np.concatenate(states, axis=1)
    order = np.argsort(times, kind="stable")
    return dict(
        t=times[order],
        y=states[:, order],
        start=start,
        pieces=pieces,
        actions=actions,
        nfev=nfev,
        final=y,
        end=stopped if stopped is not None else end,
        floor_time=stopped,
        method=method,
        rtol=rtol,
        sample=sample,
        solver_status="success",
        numerical_floor=floor,
    )


ORBIT_CACHE = {}


TREATED_ORBITS = {}


def bee_orbit(base):
    if base not in ORBIT_CACHE:
        ORBIT_CACHE[base] = healthy_orbit(base)
    return ORBIT_CACHE[base]


def mite_rhs(t, y, model):
    # Counts are hive workers, foragers, mites on adult bees and mites in brood.
    H, F, VP, VR = y
    N = H + F
    p = model.bees
    laying = p.laying(t)
    if model.laying_shape == "quarters":
        # Four equal 91.25-d seasons; mean L remains L0.
        laying = p.L * (0.0, 1.5, 1.5, 1.0)[int(t % 365 // 91.25)]
    recruitment = H * (p.alpha - p.sigma * F / (p.k + N))
    dH = laying * N / (p.w + N) - recruitment - p.gamma * N * H
    dF = recruitment - p.m * F - model.harm(N, VP, VR) * F
    # Mites can enter new brood cells only while brood is present.
    brood = model.brood(t)
    a = model.invasion * N if brood else 0.0
    nu, d = (model.offspring, model.delta) if brood else (1.0, model.delta_w)
    return np.array([dH, dF, nu * model.emergence * VR - (a + d) * VP, a * VP - model.emergence * VR])


@dataclass(frozen=True)
class Mites:
    bees: Booton = field(default_factory=lambda: Booton(mu=0, psi=172))
    c: float = 1.0
    coupling: str = "ratio"
    emergence: float = 1 / 11.75
    delta: float = 0.006
    delta_w: float = 0.002
    invasion: float = 8e-6
    offspring: float = 1.42  # emerging females INCLUDING the surviving mother
    reference_N: float = 25000.0
    reference_fraction: float = 0.35
    seasonal: bool = False
    winter_start: float = 288.0  # 16 October, day zero = 1 January
    winter_end: float = 105.0  # 16 April; explicit modelling assumption
    laying_shape: str = "cosine"

    def __post_init__(self):
        if self.bees.mu != 0:
            raise ValueError("Mite harm replaces mu; bees.mu must be zero")
        if self.coupling not in ("ratio", "mass_action", "mass_phoretic"):
            raise ValueError("unknown coupling")
        if self.laying_shape not in ("cosine", "quarters"):
            raise ValueError("unknown laying shape")
        if min(self.c, self.delta, self.delta_w, self.invasion) < 0 or self.emergence <= 0:
            raise ValueError("rates must be nonnegative; emergence positive")

    def with_(self, **kw):
        return replace(self, **kw)

    def brood(self, t):
        return not self.seasonal or self.winter_end <= t % 365 < self.winter_start

    def matrix(self, N, brood=True):
        a = self.invasion * N if brood else 0.0
        # Existing brood empties over 11.75 d; no new offspring during brood break.
        nu, d = (self.offspring, self.delta) if brood else (1.0, self.delta_w)
        return np.array([[-a - d, nu * self.emergence], [a, -self.emergence]])

    def invasion_threshold(self):
        if self.offspring <= 1 or self.invasion == 0:
            return np.inf
        return self.delta / (self.invasion * (self.offspring - 1))

    def harm(self, N, VP, VR):
        if self.coupling == "ratio":
            return self.c * VP / np.maximum(N, 1e-12)
        if self.coupling == "mass_phoretic":
            return self.c * VP / self.reference_N
        # beta = c*f_P/N_ref: same harm at N_ref and f_P_ref.
        return self.c * self.reference_fraction * (VP + VR) / self.reference_N

    def rhs(self, t, y):
        return mite_rhs(t, y, self)


def fitted_growth(N, period, rate=0.021, emergence=1 / 11.75, delta=0.006):
    """Solve the phoretic residence time and characteristic polynomial exactly."""
    a = 1 / period - delta
    gamma = a / N
    nu = (rate + a + delta) * (rate + emergence) / (emergence * a)
    fraction = (rate + emergence) / (rate + emergence + a)
    return dict(
        N=N,
        period=period,
        invasion=gamma,
        offspring=nu,
        fraction=fraction,
        threshold=delta / (gamma * (nu - 1)),
    )


def infestation(y):
    y = np.asarray(y)
    return 100 * y[2] / np.maximum(y[0] + y[1], 1e-12)


def initial_state(bees, percent, model, brood=True):
    N = sum(bees)
    VP = percent * N / 100
    if brood:
        r = max(np.linalg.eigvals(model.matrix(N)).real)
        VR = model.invasion * N * VP / (r + model.emergence)
    else:
        VR = 0.0
    return np.r_[bees, VP, VR]


BASE = Mites(bees=Booton(mu=0, eps=0.6, psi=172), c=0.14678)


COUPLINGS = {"ratio": (0.1, 0.182), "mass_phoretic": (0.1, 0.182), "mass_action": (1.48, 2.69)}


INTRO = 125


YEARS = 10


def with_brood_length(model, length, centre=196.5):
    if not 0 < centre - length / 2 < centre + length / 2 < YEAR:
        raise ValueError("invalid brood season")
    return model.with_(seasonal=True, winter_end=centre - length / 2, winter_start=centre + length / 2)


def schedule(days_of_year, years, pP, pR, loss):
    """Expand unique calendar days over years 0 through years-1."""
    days = sorted(days_of_year)
    if not isinstance(years, (int, np.integer)) or years < 0:
        raise ValueError("years must be a nonnegative integer")
    if len(set(days)) != len(days) or not all(0 <= day < YEAR for day in days):
        raise ValueError("treatment days must be unique and in [0, 365)")
    if not all(0 <= fraction <= 1 for fraction in (pP, pR, loss)):
        raise ValueError("treatment fractions must be in [0, 1]")
    return [(YEAR * year + day, pP, pR, loss) for year in range(years) for day in days]


@dataclass(frozen=True)
class Policy:
    name: str
    days: tuple
    efficacy: float
    brood_kill: bool = False
    loss: float = 0.0
    trigger: float | None = None
    max_pulses_per_year: int | float = np.inf
    min_spacing_days: float = 28.0
    sampling_interval: int = 28

    def __post_init__(self):
        schedule(self.days, 0, *self.fractions)
        if self.name == "untreated" and (
            self.days or self.efficacy or self.brood_kill or self.loss or self.trigger is not None
        ):
            raise ValueError("untreated control cannot schedule actions")
        if (not self.days and self.name != "untreated") or (
            self.trigger is not None and not self.trigger > 0
        ):
            raise ValueError("policy requires days and a positive trigger, if used")
        if self.sampling_interval not in (14, 28, 56):
            raise ValueError("sampling interval must be 14, 28 or 56 days")
        if self.max_pulses_per_year not in (1, 2, 3, np.inf) or self.min_spacing_days < 0:
            raise ValueError("invalid adaptive cap or minimum spacing")

    @property
    def fractions(self):
        return self.efficacy, self.efficacy if self.brood_kill else 0.0, self.loss

    def pulses(self, start, end):
        """Calendar candidates in [start, end), including fractional days."""
        year = int(start // YEAR)
        return [
            (day + YEAR * year, p, r, loss)
            for day, p, r, loss in schedule(self.days, int(np.ceil(end / YEAR)) - year, *self.fractions)
            if start <= day + YEAR * year < end
        ]


def named_policy(
    name,
    efficacy,
    day=None,
    trigger=3.0,
    *,
    loss=0.0,
    max_pulses_per_year=np.inf,
    min_spacing_days=28.0,
    sampling_interval=28,
):
    days = {
        "soft": (235,),
        "harsh": (235,),
        "winter": (20,),
        "late_aug": (235,),
        "split": (20, 235),
        "adaptive": tuple(range(0, YEAR, sampling_interval)),
        "untreated": (),
    }
    return Policy(
        name,
        days[name] if day is None else (day,),
        efficacy,
        brood_kill=name == "harsh",
        loss=loss,
        trigger=trigger if name == "adaptive" else None,
        max_pulses_per_year=max_pulses_per_year,
        min_spacing_days=min_spacing_days,
        sampling_interval=sampling_interval,
    )


def adaptive_clock(policy):
    """Stateful calendar cap and spacing shared by the solver and trace replay."""
    applied_per_year = {}
    last_pulse = -np.inf

    def accept(day, measured):
        nonlocal last_pulse
        year = int(day // YEAR)
        used = applied_per_year.get(year, 0)
        if (
            used < policy.max_pulses_per_year
            and day - last_pulse >= policy.min_spacing_days
            and measured > policy.trigger
        ):
            applied_per_year[year] = used + 1
            last_pulse = day
            return True
        return False

    return accept


def policy_run(state, model, policy, span, *, observation_log=None, **options):
    """Integrate to a low numerical floor for sustained-failure classification."""
    candidates = policy.pulses(*span)
    cuts = seasonal_cuts(model, *span)
    if policy.trigger is None:
        return integrate(model.rhs, state, span, cuts=cuts, pulses=candidates, **options)

    samples = {pulse[0] for pulse in candidates}
    accept = adaptive_clock(policy)

    def trigger(day, y):
        if day in samples:
            measured = float(infestation(y))
            pulse = accept(day, measured)
            if observation_log is not None:
                observation_log.append((day, measured, pulse))
            if pulse:
                return policy.fractions
        return None

    return integrate(model.rhs, state, span, cuts=[*cuts, *samples], trigger=trigger, **options)


class Counted:
    """Wrap a right-hand side and count evaluations (computational cost)."""

    def __init__(self, f):
        self.f = f
        self.n = 0

    def __call__(self, t, y):
        self.n += 1
        return self.f(t, y)


def rk4(f, t_span, y0, h, dtype=float):
    t0, t1 = t_span
    n = int(round((t1 - t0) / h))
    if not np.isclose(n * h, t1 - t0):
        raise ValueError("step must divide the interval")
    fc = Counted(f)
    # dtype=np.float32 runs the same scheme in single precision (round-off study).
    y = np.array(y0, dtype=dtype)
    h = dtype(h)
    ts = t0 + h * np.arange(n + 1)
    ys = np.empty((n + 1, y.size), dtype=dtype)
    ys[0] = y
    for i in range(n):
        t = ts[i]
        k1 = fc(t, y)
        k2 = fc(t + h / 2, y + h * k1 / 2)
        k3 = fc(t + h / 2, y + h * k2 / 2)
        k4 = fc(t + h, y + h * k3)
        y = y + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        ys[i + 1] = y
    return ts, ys, fc.n


def _solve(fun, a, b, initial, method="Radau"):
    sol = solve_ivp(fun, (a, b), initial, method=method, rtol=2e-9, atol=2e-11, dense_output=True)
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol


def _healthy_bees(base):
    return bee_orbit(base)


def _treated_bees(base, losses):
    key = base, losses
    if key not in TREATED_ORBITS:
        TREATED_ORBITS[key] = shoot_treated_bees(base, losses)
    return TREATED_ORBITS[key]


def shoot_treated_bees(base, losses):
    """Shoot the healthy periodic orbit with its actual adult-loss pulses."""
    pulses = dict(losses)
    cuts = sorted({0.0, YEAR, *pulses})

    def trace(state):
        pieces = []
        for a, b in zip(cuts[:-1], cuts[1:]):
            sol = _solve(base.rhs, a, b, state * (1 - pulses.get(a, 0.0)), method="DOP853")
            state = sol.y[:, -1]
            pieces.append((b, sol.sol))
        return state, pieces

    fit = root(lambda state: trace(state)[0] - state, _healthy_bees(base)(0))
    end, pieces = trace(fit.x)
    if np.max(abs(end - fit.x)) > 0.001 or min(fit.x) <= 0:
        raise RuntimeError("could not close the healthy treated orbit")

    def orbit(day):
        phase = day % YEAR
        return next(sol(phase) for stop, sol in pieces if phase < stop)

    return orbit


def _transition(model, orbit, a, b):
    brood = model.brood((a + b) / 2)

    def rhs(t, phi):
        # Stay on the current side of any bee-loss jump.
        N = np.sum(orbit(min(max(t, np.nextafter(a, b)), np.nextafter(b, a))))
        return (model.matrix(N, brood) @ phi.reshape(2, 2)).ravel()

    return _solve(rhs, a, b, np.eye(2).ravel()).sol


def mite_monodromy(model, bee_orbit=None, policy=None):
    """Linear mite map, from just before day zero to just before the next year."""
    active = policy is not None and policy.trigger is None
    pulses = policy.pulses(0, YEAR) if active else []
    losses = tuple((day, loss) for day, _, _, loss in pulses if loss)
    if losses:
        orbit = _treated_bees(model.bees, losses)
    else:
        orbit = bee_orbit if bee_orbit is not None else _healthy_bees(model.bees)

    cuts = sorted({0.0, YEAR, *seasonal_cuts(model, 0, YEAR), *(pulse[0] for pulse in pulses)})
    kills = {day: np.diag([1 - p, 1 - r]) for day, p, r, _ in pulses}
    phi = np.eye(2)
    for a, b in zip(cuts[:-1], cuts[1:]):
        phi = _transition(model, orbit, a, b)(b).reshape(2, 2) @ kills.get(a, np.eye(2)) @ phi
    return phi


def rho(monodromy):
    return float(max(abs(np.linalg.eigvals(monodromy))))


def _sample_pieces(run, end):
    for a, b, f in run["pieces"]:
        b = min(b, end)
        if b > a:
            grid = np.unique(np.r_[np.arange(a, b, run["sample"]), b])
            yield a, b, f, grid, f(grid)[:2].sum(0)


def _threshold_intervals(run, pieces, threshold, end, direction):
    intervals = []
    piece_starts = set()
    previous_above = False
    for a, b, f, grid, adults in pieces:
        vals = direction * (adults - threshold)
        if previous_above and vals[0] > 0:
            piece_starts.add(a)
        previous_above = vals[-1] > 0
        if not np.any(vals > 0):
            continue
        if np.all(vals > 0):
            intervals.append([a, b])
            continue
        crossings = np.flatnonzero(vals[:-1] * vals[1:] < 0)
        roots = [
            brentq(lambda t: float(f(t)[:2].sum() - threshold), grid[i], grid[i + 1], xtol=1e-9)
            for i in crossings
        ]
        edges = sorted({a, b, *roots, *grid[vals == 0]})
        for u, v in zip(edges[:-1], edges[1:]):
            if direction * (f((u + v) / 2)[:2].sum() - threshold) > 0:
                intervals.append([u, v])
    # A terminal pulse has no following smooth piece. It can still constitute
    # a first crossing, but cannot confirm positive persistence beyond follow-up.
    if direction < 0:
        for action in run["actions"]:
            if action["day"] <= end and sum(action["after"][:2]) < threshold:
                intervals.append([action["day"], action["day"]])
    merged = []
    for a, b in sorted(intervals):
        # For recovery, an exact threshold touch inside a smooth piece
        # interrupts time strictly above. Adjacent seasonal pieces can join.
        if merged and a <= merged[-1][1] + 1e-7 and (direction < 0 or a in piece_starts):
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def _outcome(run, intervals, threshold, dwell, end):
    confirmed = [a + dwell for a, b in intervals if b - a >= dwell - 1e-7]
    hit = confirmed[0] if confirmed else None
    keep = run["t"] <= end
    return dict(
        threshold=threshold,
        persistence_days=dwell,
        followup_end=end,
        minimum_population=float(run["y"][:2, keep].sum(0).min()),
        first_crossing=intervals[0][0] if intervals else None,
        operational_failure=hit,
    )


def dip_outcomes(run, thresholds, dwells, recovery_days, horizon):
    """Evaluate sustained dips and subsequent continuous recovery on one trajectory."""
    end = min(run["end"], horizon)
    collapse_day = (
        run["floor_time"] if run["floor_time"] is not None and run["floor_time"] <= horizon else None
    )
    pieces = list(_sample_pieces(run, end))
    below_100 = _threshold_intervals(run, pieces, 100.0, end, -1)
    if below_100:
        below_100_day = below_100[0][0]
    elif run["y"][:2, 0].sum() < 100:
        below_100_day = run["start"]
    else:
        below_100_day = None
    results = []
    for threshold in thresholds:
        below = _threshold_intervals(run, pieces, threshold, end, -1)
        above = (
            _threshold_intervals(run, pieces, threshold, end, 1)
            if any(b - a >= min(dwells) - 1e-7 for a, b in below)
            else []
        )
        for dwell in dwells:
            result = _outcome(run, below, threshold, dwell, end)
            hit = result["operational_failure"]
            returned = next(
                (
                    max(a, hit)
                    for a, b in above
                    if hit is not None and b - max(a, hit) >= recovery_days - 1e-7
                ),
                None,
            )
            if collapse_day is not None:
                label = "collapsed"
            elif returned is not None:
                label = "dip_recovered"
            elif hit is not None:
                label = "dip_alive_unrecovered"
            else:
                label = "no_dip"
            results.append(
                dict(
                    **result,
                    dip_classification=label,
                    recovery_start=returned,
                    recovery_confirmed=(returned + recovery_days if returned is not None else None),
                    collapse_day=collapse_day,
                    below_100_day=below_100_day,
                    time_to_collapse=(
                        collapse_day - run["start"] if collapse_day is not None else None
                    ),
                )
            )
    return results


def finite_run(
    model,
    policy,
    load,
    size=1.0,
    phase=INTRO,
    *,
    initial=None,
    years=YEARS,
    rtol=1e-7,
    sample=2.0,
    sensitivity=False,
    observation_log=None,
):
    if initial is None:
        initial = initial_state(bee_orbit(model.bees)(phase) * size, load, model, model.brood(phase))
    end = phase + years * YEAR
    run = policy_run(
        initial,
        model,
        policy,
        (phase, end),
        floor=1.0,
        method="LSODA",
        rtol=rtol,
        max_step=14.0,
        sample=sample,
        observation_log=observation_log,
    )
    thresholds, dwells = (
        ([500.0, 1000.0, 2000.0], [0.0, 14.0, 30.0]) if sensitivity else ([1000.0], [14.0])
    )
    outcomes = dip_outcomes(run, thresholds, dwells, 30.0, end)
    primary = next(
        row for row in outcomes if row["threshold"] == 1000 and row["persistence_days"] == 14
    )
    actions = run["actions"]
    adult_loss = sum(sum(action["removed"][:2]) for action in actions)
    followup_years = (run["end"] - phase) / YEAR
    previous = next(
        (
            float(sol(end - YEAR)[2:].sum())
            for a, b, sol in reversed(run["pieces"])
            if a <= end - YEAR <= b
        ),
        None,
    )
    mites = float(run["final"][2:].sum())
    result = dict(
        **primary,
        primary_dip=primary["operational_failure"] is not None,
        final_adults=float(sum(run["final"][:2])),
        final_mites=mites,
        below_one_and_declining=(
            previous is not None and primary["collapse_day"] is None and mites < 1 and mites <= previous
        ),
        actions=len(actions),
        adult_loss=adult_loss,
        followup_years=followup_years,
        pulses_per_year=len(actions) / followup_years if followup_years else None,
        loss_per_year=adult_loss / followup_years if followup_years else None,
        first_pulse=actions[0]["day"] if actions else None,
    )
    if sensitivity:
        result["sensitivity"] = outcomes
    return run, result
