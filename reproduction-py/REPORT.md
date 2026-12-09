# Suppressing Varroa invasion and protecting a seasonal honeybee colony

*Executable notebook: [honeybee_varroa.ipynb](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/honeybee_varroa.ipynb) · Repository: [Modelling-and-simulation-Honeybee-Colony](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony)*

## 1. Problem and scope

A beekeeper must choose when to treat a hive against the parasitic mite *Varroa destructor*. I treat this as an engineering decision. The design variables are when to pulse, how many pulses are allowed per year, and whether to act on a fixed calendar or on a measurement. Each pulse kills mites and may also cost adult bees.

The decision has two objectives, and they need not agree. The first is **suppression**: a small mite introduction should shrink year on year. That is a linear stability question about the healthy annual cycle. The second is **protection**: a colony that already carries a finite mite load should stay above 1,000 adults, the level below which it is treated as failing. That is a nonlinear, finite-time question, and the answer depends on the size and timing of the introduction.

The system is one managed colony on a 365-day calendar. There is no immigration, swarming or weather noise, and disease and winter-bee physiology are not modelled explicitly. I build the smallest adult-bee model first and add stress, seasonality, mites and treatment in stages. Each stage adds one behaviour and one analysis method. The mite growth and harm parameters are scenario inputs, not field-calibrated values, so the results compare mechanisms and policies; they are not forecasts for a particular apiary (§9).

## 2. What kind of dynamical system this is

The final model is a four-dimensional, **periodically forced, piecewise-smooth, impulsive** system. Laying follows a smooth annual cosine. Mite reproduction switches on and off with the brood season, which makes the vector field discontinuous in time. Treatments are instantaneous multiplicative jumps in the state. The natural object is therefore the **stroboscopic Poincaré map** $P$: the exact flow over one year, sampled on a fixed calendar day.

The tools follow from that structure:

- eigen-analysis of equilibria, and natural-parameter continuation with a determinant condition for folds;
- **Newton shooting** for fixed points of $P$ and its annual folds;
- **Floquet multipliers** of the linear mite block along the periodic bee orbit (the monodromy matrix);
- finite-time **Lyapunov exponents** of $P$ as a chaos screen;
- event-located, discontinuity-aware integration, with a separate check of explicit and implicit Runge–Kutta methods.

## 3. Model ladder

| Stage | State dim. | Added | New behaviour | Method |
|---|---|---|---|---|
| Khoury | 2 | eclosion, recruitment, forager death | extinction threshold in forager mortality | closed-form equilibrium, eigenvalues, scaling |
| Booton | 2 | stress $\mu/(\phi+N)$, crowding | bistability, saddle-node fold, hysteresis | Newton continuation, $\det J=0$ |
| Seasonal Booton | 2, $T$-periodic | laying $L(t)$ | the fold moves to lower stress | Newton shooting on $P$, $\det(DP-I)=0$ |
| Mites, constant $N$ | 2, linear | phoretic and brood mites | invasion threshold in colony size | determinant sign |
| Coupled seasonal | 4, piecewise-smooth | brood switch, three harm laws | Floquet invasion threshold, transcritical exchange | monodromy, Poincaré map, Lyapunov exponents |
| Treatment | 4, impulsive | pulses, triggers, caps, adult cost | failure before the first pulse | event location, paired ensembles |

![System diagram](outputs/figures/system_diagram.png)

*Figure 1. Stage-6 states and couplings. The dashed grey arrow marks the adult count setting the invasion rate. Purple arrows are treatment pulses; the dashed one acts only under the harsh policy.*

**Adult bees.** $H$ counts hive workers and $F$ foragers, the older workers who fly out, and $N=H+F$. *Eclosion*, the emergence of new adults from pupae, adds $LN/(w+N)$ hive workers per day. Recruitment moves workers from $H$ to $F$ at $HR$, with $R=\alpha-\sigma F/N$, and foragers die at rate $m$. The positive equilibrium branch reaches zero at $m\approx0.355$ per day. There it meets the extinction state and exchanges stability with it (a transcritical bifurcation), reproducing the published threshold. At $m=0.24$ the colony settles to 8,458 adults, with eigenvalues $-0.014$ and $-0.83$ per day.

**Stress.** Booton adds a loss $S=\mu/(\phi+N)$ to both worker groups. Its total, $SN$, saturates at $\mu$ bees per day, so a small colony suffers a higher per-capita loss: a strong Allee effect. At $\mu=150$ bees/day a stable colony near (21,643, 8,380) coexists with the stable extinction state. The two are separated by a saddle near (2,927, 1,064), whose stable manifold is the basin boundary (Figure 2). As $\mu$ increases, the stable state and the saddle approach each other and annihilate in a saddle-node fold at $\mu=287.72$. Recovery time diverges at the fold, and a slow stress ramp shows hysteresis: once the colony has collapsed past the fold, lowering the stress does not bring it back.

![Booton phase portrait](outputs/figures/booton_phase.png)

*Figure 2. Booton model. (a) Phase plane at $\mu=150$: the separatrix divides colonies that recover from those that die out. (b) Equilibrium branches against stress, with a slow ramp up and back down that collapses past the fold and does not return. (c) Recovery time diverging at the fold.*

**Seasonality.** With $L(t)=L[1+0.6\cos(2\pi(t-172)/365)]$, Newton shooting on $P(y)=y$ together with $\det(DP-I)=0$ places the annual fold at $\mu=131.72$, less than half the unforced value.

**Mites.** *Phoretic* mites $V_P$ ride on adult bees; brood mites $V_R$ sit in *capped brood*, sealed cells where they reproduce. During the brood season

$$\dot V_P=\nu s_eV_R-(a+\delta)V_P,\qquad \dot V_R=aV_P-s_eV_R,\qquad a=\gamma_mN,$$

where $\gamma_m$ is the invasion coefficient into brood, $s_e=1/11.75$ per day is the emergence rate, and $\nu=1.42$ females return per emergence. In the *brood break* (winter), $a=0$, $\nu=1$ and phoretic mortality drops to $\delta_w$. With constant $N$, rare mites grow when $N>\delta/[\gamma_m(\nu-1)]=1{,}786$ adults. Mites harm the colony by adding forager mortality $bF$. The three harm laws are ratio harm $b=cV_P/N$, phoretic mass harm $b=cV_P/N_{\rm ref}$ and total-mite mass action $b=0.35c(V_P+V_R)/N_{\rm ref}$. They differ in how harm scales when the colony shrinks.

## 4. Variables, parameters and assumptions

| Symbol | Meaning | Value |
|---|---|---|
| $H,F,N$ | hive workers, foragers, adults | state (bees) |
| $V_P,V_R$ | phoretic and brood mites | state (mites) |
| $L,w$ | peak eclosion, half-saturation | 2,000 bees/day, 27,000 bees |
| $\alpha,\sigma,m$ | recruitment, inhibition, forager death | 0.25, 0.75, 0.1 per day |
| $\mu,\phi,\gamma$ | stress, stress offset, crowding | varied, 0.402, $10^{-7}$ |
| $s_e,\delta,\delta_w$ | emergence, mite death in brood and winter | 1/11.75, 0.006, 0.002 per day |
| $\gamma_m,\nu$ | invasion coefficient, females per emergence | $8\times10^{-6}$ per bee per day, 1.42 |
| $c$ | harm strength | scenario band |
| $p,\ell$ | kill fraction and adult loss per pulse | 0.95–0.99; 0–5% |

Assumptions:

- One colony, a deterministic calendar, a brood season of 128–183 days centred on day 196.5, and no immigration.
- A pulse acts instantaneously. Phoretic treatment kills only $V_P$; the harsh policy also kills $V_R$ and removes adults.
- Triggered policies observe $100V_P/N$ every 28 days and treat above 3 mites per 100 adults. The observation is exact and free; a real wash sample of about 300 bees would add sampling error, and 14 inspections a year are not costed.
- Harm, invasion and offspring rates are reconstructed scenario values. Their provenance is in the [parameter ledger](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/PARAMETER_PROVENANCE.md).

## 5. Scales and multi-scale structure

Khoury scaled by $w$ and $1/\alpha=4$ days has three groups: $L/(\alpha w)=0.296$, $\sigma/\alpha=3$ and $m/\alpha=0.96$. The scaled and dimensional runs agree to $2\times10^{-8}$ bees. Scaling the mite system by 25,000 adults and $1/s_e$ reproduces the annual endpoint to $7\times10^{-9}$.

| Process | Time (days) |
|---|---:|
| fast bee mode (Booton, healthy) | 1.5 |
| mite relaxation onto growing mode | 3.0 |
| phoretic residence $1/(a+\delta)$ | 4.9 |
| emergence $1/s_e$ | 11.8 |
| mite doubling | 32.6 |
| slow bee mode | 60.6 |
| brood season | 128–183 |
| forcing period $T$ | 365 |

The mite clock is fast compared with the forcing: $\varepsilon=1/(s_eT)=0.032$. The bee Jacobian has a stiffness ratio of 40 at the healthy state. Near extinction the fast rate approaches $\mu/\phi\approx137$ per day, but the ratio is only 2.8. What makes the problem stiff there is the product of that rate and the integration window. This is why Radau needs 13 evaluations per day near extinction while RKF45 needs 780.

The scale separation suggests an **adiabatic** multiplier: freeze $N$, grow at the leading eigenvalue of the mite matrix, and let a pulse remove the phoretic share $f_P$ of that eigenvector,
$\rho_{\rm ad}=\exp(\int_0^T\lambda_{\rm dom}\,dt)(1-p f_P)$. Away from the brood switches it overestimates the exact Floquet multiplier by 5–7% (Figure 3). It fails near the switches. At switch-on every mite is still phoretic, although the frozen mode puts most of them in brood, which gives up to 15-fold error. After switch-off the residual brood decays as $e^{-s_e\tau}$, and the survivor factor $1-p$ magnifies that residue: at 95% kill the error stays above 10% for 55–57 days, about five emergence times. This locates where the separation of scales breaks down. It is also why every result below uses the exact monodromy. The monodromy is the year-long flow of the linear mite block along the periodic bee orbit, integrated piecewise and with no averaging, so $\rho$ involves no scale assumption.

![Adiabatic against exact multiplier](outputs/figures/adiabatic.png)

*Figure 3. Error of the adiabatic multiplier for a single 95% pulse on each day; brood switches dotted.*

## 6. Accuracy, stability and cost

![Solver verification](outputs/figures/solver_verification.png)

*Figure 4. (a) RK4 error against step in float64 and float32, with the round-off floor. (b) Work against precision for RK4 and RKF45.*

For RK4 on Khoury the last step halving gives an observed order of 4.15. The real-axis stability bound $h|\lambda|<2.785$ gives a step limit of 2.66 days, and a 4-day step indeed diverges. At a quarter-day step, RK4 spends 640 evaluations for a 0.0020-bee error. RKF45 at tolerance $10^{-5}$ reaches 0.00038 bees with 168, rejected steps included.

Halving down to $2^{-10}$ days exposes round-off. In float32 the error is smallest, $2\times10^{-4}$ bees, near $h=0.25$ days and then grows roughly like $n u$, where $n$ is the step count and $u=6\times10^{-8}$. In float64 the error follows $h^4$ down to $2\times10^{-11}$ bees, which is the accuracy of the DOP853 reference itself; it differs from Radau by $4\times10^{-11}$. The float32 floor lies seven orders of magnitude above the float64 one.

Three design choices protect accuracy in the experiments:

- **Discontinuities.** Every run is split at brood switches and pulses, and each piece is evaluated strictly on its own side. A step that straddled a jump would lose its order of accuracy and mislead the error controller.
- **Event location.** Crossings of 1,000 and 100 adults are bracketed on the sampling grid and located by `brentq` on the dense output.
- **Jacobians.** These use central differences with relative step $10^{-6}$, close to the optimum $u^{1/3}$.

Tolerances are $10^{-7}$ to $10^{-8}$ for ensembles and $2\times10^{-9}$ for transition matrices. Further checks are agreement between Radau and BDF, exponential-product identities for the monodromy, and closure of the treated orbit ([checks](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/checks.json)).

**Lyapunov method.** A finite-difference tangent of $P$ is advanced and renormalised every year. Two perturbation sizes, $10^{-5}$ and $10^{-6}$, run after a 200-year warm-up. Windows of 50, 100 and 200 years are compared, and a run is extended to 400 years if the estimate drifts by more than 0.01 per year or the signs disagree. Cost grows with draws, policies, harm laws and simulated years, and the cached runs record their seeds, workers and wall-clock times.

## 7. Invasion threshold, bifurcations and chaos screen

Rare mites follow the linear block along the healthy orbit. Their annual multiplier $\rho$ is the leading Floquet multiplier of the monodromy matrix, including any pulse matrices. **$\rho=1$ is a gain/loss threshold**: in-brood reproduction over the year exactly balances mite death plus treatment kill. Untreated, $\rho$ rises from 20 to 87 as the brood season lengthens from 128 to 183 days.

![Kill needed for invasion threshold](outputs/figures/invasion.png)

*Figure 5. Kill needed for $\rho=1$ against the day of a single annual pulse: phoretic pulses (solid) fail during the brood season; harsh pulses (dashed) need the same kill on any day.*

Brood shields mites from phoretic treatment, so the same kill is worth less when $f_P$ is small. A single phoretic pulse on day 20, in the broodless winter, needs 95.00%, 97.65% or 98.88% kill for the three seasons. At 99% kill in the 183-day season, $\rho=0.892$. Killing 99% of the brood mites as well lowers this only to 0.872, because almost no mites are in brood on day 20.

In the nonlinear annual map, a coexistence fixed point of $P$ (mites and bees persisting together) grows out of the mite-free cycle as winter kill falls below the threshold. Its leading multiplier approaches one, and stability passes from one branch to the other. Branch continuation classifies this as a **transcritical** bifurcation for all three harm laws. At lower kill the coexistence point disappears and orbits leave the map through colony failure.

![Transcritical exchange](outputs/figures/transcritical.png)

*Figure 6. (a) Coexistence branch meeting the mite-free cycle at the threshold kill; (b) leading multipliers of the two cycles crossing one; (c) yearly mite totals for three kills under ratio harm.*

**Chaos screen.** Short exponents were positive in 13 of 71 cases, all within 0.002 of the threshold kill, where convergence is slow. The long follow-up resolved 14 of 16 cases as converging to a fixed point, with the exponent matching $\log\rho$ of its Jacobian; the other 2 remain unresolved at the boundary. There is no evidence of sustained chaos in the tested range.

## 8. Treatment as a design problem

**Problem statement.**

- *Design variables:* pulse days, the annual cap, the trigger level, the sampling interval and the adult cost per pulse.
- *Objectives:* minimise the fraction of colonies with a *primary dip* (14 continuous days below 1,000 adults) and the fraction that *collapse* (fall below 1 adult), within ten years.
- *Constraints:* the same kill, adult cost and pulse budget within each comparison.

Two families of fixed schedule are compared with the triggered rule. **Suppression-optimised** dates are the exhaustive grid optimum of mean local invasion over the three seasons: day 105 for one pulse, and days 20 and 105 for two. Each evaluation is one cheap monodromy, so enumerating all 365 days needs no stochastic optimiser. **Protection-optimised** dates minimise the mean of the collapse and dip fractions after a day-125 introduction. They are searched on 64 training draws from a separate seed (single days on a 7-day grid, pairs on a 28-day grid, then local refinement) and give day 281 for one pulse and days 245 and 294 for two. This gives the calendar its best case. The comparison is therefore **open-loop control** (calendar) against **feedback control** (triggered on $100V_P/N$), with the open loop tuned for either objective.

![Healthy-size outcomes by load](outputs/figures/healthy_load.png)

*Figure 7. Outcome by initial load for each policy (ratio harm, 183 days, 99% kill). Triangles mark loads where dip status changes.*

The first counterexample needs no ensemble. Winter treatment at 99% kill suppresses rare mites ($\rho=0.892$). Yet a healthy colony seeded on day 125 at 0.5 mites per 100 adults falls below 1,000 adults on day 324 and qualifies as a dip on day 338. Its first scheduled pulse is on day 385. **Local suppression does not imply protection**, because the damage happens before the open-loop schedule acts.

![Counterexample](outputs/figures/counterexample.png)

*Figure 8. One colony seeded on day 125: with a winter pulse ($\rho=0.89$) it fails before its first pulse; under the triggered rule it survives.*

A paired Latin hypercube of 256 draws varies harm strength, phoretic residence, efficacy, season length and initial load. Each draw runs every policy from the same initial state at 2% adult loss per pulse:

| Policy (2% adult loss per pulse) | Ratio: collapses / dips | Phoretic mass | Mass action | Pulses/yr, mass laws |
|---|---:|---:|---:|---:|
| Triggered, ≤1 pulse/yr | 256 / 256 | 200 / 253 | 223 / 256 | 1.23 |
| Fixed for suppression, day 105 | 256 / 256 | 237 / 256 | 256 / 256 | 0.29 |
| Fixed for protection, day 281 | 256 / 256 | 16 / 252 | 31 / 246 | 1.00 |
| Triggered, ≤2 pulses/yr | 255 / 255 | 166 / 240 | 37 / 256 | 1.98 |
| Fixed for suppression, days 20, 105 | 256 / 256 | 229 / 256 | 243 / 256 | 1.17 |
| Fixed for protection, days 245, 294 | 254 / 254 | 0 / 151 | 1 / 156 | 2.00 |
| Triggered, uncapped | 154 / 170 | 0 / 0 | 0 / 0 | 3.00 |

*Table 1. Counts out of 256 paired draws. The 0% and 2% cost arms differ by at most one collapse and two dips.*

![Ensemble outcomes](outputs/figures/ensemble.png)

*Figure 9. Outcome classes by policy and harm law across the original-policy ensemble.*

![Matched budgets](outputs/figures/matched_budget.png)

*Figure 10. Collapse and dip fractions against pulses per colony-year for the triggered, suppression-optimised and protection-optimised families at 2% adult loss; numbers in markers give pulses allowed per year.*

Which open loop the feedback rule is compared with matters. Against suppression-optimised dates, capped feedback wins on collapse under both mass laws (under mass action at two pulses, 37 against 243). Against protection-optimised dates it loses: with two pulses, 0 against 166 collapses under phoretic mass harm and 1 against 37 under mass action, and fewer dips (151 and 156 against 240 and 256). A capped trigger spends its allowance on the first crossings of the season and has none left in autumn, when the protection-optimised dates act. Removing the cap eliminates both collapses and dips under the mass laws, at about three pulses per colony-year, and it lies on the Pareto front. [Protection-optimised schedules](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/cache/finite_fixed.json)

Under ratio harm, the comparison shows that no tested schedule can protect the colony. Ratio harm intensifies as the colony shrinks, and over the sampled range every suppression-optimised run collapses before its first pulse. Protection-optimised dates deliver pulses in most runs (only 216 of 1,024 collapse first) but still lose 254–256 of 256 colonies. Even the uncapped trigger loses 154 of 256 colonies. This is a property of the harm law, not of the schedule.

Raising the adult cost from 0 to 5% leaves collapse unchanged in the factorial sweep (45 of 64 for a two-pulse trigger under phoretic mass harm) while direct losses rise to 2,900 adults per year. Rankings also depend on introduction day. Under ratio harm the two-pulse trigger has 1.6 percentage points more dips than two suppression-optimised pulses for a day-35 introduction, but 23.4 points fewer for day 280. The protection-optimised dates, tuned to day 125, lose their edge when mites arrive at other times. After day-125 and day-200 introductions they match or beat the two-pulse trigger under the mass laws, but for day-35 and day-280 introductions the trigger does better in five of the six harm-law–day cases. Under ratio harm after day 35, for example, the trigger collapses 27% of colonies against 97%. The uncapped trigger has the lowest collapse and dip fractions on every day and harm law. A feedback rule does not need to know when mites arrive ([introduction-day figure](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/figures/introduction_day.png)).

## 9. Sensitivity

Initial conditions matter through both load and size. For a healthy-sized colony under ratio harm, harsh treatment starts producing dips above 4.75 mites per 100 adults and the trigger above 1.66 (Figure 7). Starting size shifts these boundaries ([outcome regions](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/figures/basins.png)). A quarter-size colony avoids dips at loads that collapse a full one, because the same ratio load means fewer mites, and invasion into brood scales with $N$: rare mites grow at 0.012 per day at 9,400 adults against 0.021 at 25,000. The trigger's response is not monotone in load, because a larger load can move its first pulse to an earlier sampling visit.

**Outcome definitions.** Repeating the ensemble with failure thresholds of 500, 1,000 and 2,000 adults and dwell times of 0, 14 and 30 days changes the triggered rule's dip count by at most two of 64. Only one ordering of policies reverses. Under ratio harm, harsh treatment loses 47 of 57 dips at 500 adults and 30 days, because those colonies fall from 500 adults to the floor within 30 days and are counted as collapses instead.

**Growth.** The main parameter uncertainty is growth. The baseline is fitted to Martin's in-brood growth rate of 0.021 per day at 25,000 adults. I keep it because that in-brood rate is the observable the model is built on. Along the healthy orbit it gives 20-fold annual growth at Martin's 128-day season, compared with his 12-fold. Longer seasons raise this to 87-fold. The alternative anchor changes only $\nu$ so that the annual multiplier is 12 at 128 days, and every pair keeps the same draw and initial state. Under that anchor, dips with the original trigger under ratio harm fall from 40 to 23 of 64, collapses from 37 to 21, and mean pulses from 3.37 to 2.36 per colony-year. The excess comes from the seasonal colony: invasion scales with $N$, and the summer colony exceeds the 25,000 adults used in the fit. Under both anchors the triggered rule has the fewest dips for every harm law ([growth sensitivity](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/figures/growth_sensitivity.png), [growth multiplier](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/figures/growth_multiplier.png)).

**Harm calibration.** The harm strength $c$ was tested against four field targets in the late-October colony, with brood absent ([calibration data](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/cache/calibration.json)).

| Target | Source | Ratio | Mass action |
|---|---|---|---|
| ≤11/100 in late October survives the winter | Gatien and Currie 2003 | $c\le0.182$ | $c\le2.69$ |
| ≥20/100 in late October falls below 1,000 adults by April | Currie and Gatien 2006; Genersch et al. 2010 | $c\ge0.100$ | $c\ge1.48$ |
| 2,000–3,600 autumn mites are lethal | Martin 2001 (model result) | needs $c\ge0.22$–$0.40$ | needs $c\ge3.25$–$5.85$ |
| 36–89 July mites collapse in the third winter (days 1,018–1,199) | Fries et al. 2006 | collapse on days 669–697 | collapse on days 646–673 |

*Table 2. October-only intervals and the two further checks, reproduced in notebook §6.*

The October rows give narrow intervals, which are the scenario bands used in the ensembles. The autumn totals need two to three times more harm: 2,000 and 3,600 mites are only 5.1 and 9.1 per 100 adults in a healthy October colony, below the 11 per 100 that must be survivable. Colonies seeded at the Gotland loads collapse about a year early, consistent with the excess mite growth. The phoretic mass band was matched to ratio harm at 25,000 adults; its own October interval (0.52–0.94) lies above it, so that law is milder than the October targets imply. No single $c$ satisfies every target.

![Harm calibration](outputs/figures/calibration.png)

*Figure 11. Largest survivable late-October load against harm strength; the green interval meets both October targets, diamonds mark the autumn totals of Martin (2001).*

## 10. Conclusions and recommendation

1. Rare-mite suppression is a Floquet threshold, $\rho=1$. Because brood shields mites, a single winter pulse needs 95–99% kill, rising with season length.
2. Suppression and protection are different objectives. A schedule with $\rho=0.89$ still lets a finite introduction push the colony through a dip before its first pulse.
3. The nonlinear transition is transcritical, and the Lyapunov screen finds no sustained chaos.
4. Under the mass harm laws, uncapped feedback control prevents every collapse and dip. With one or two pulses a year, late-season calendar dates tuned for protection beat capped feedback after a spring introduction, but they depend on knowing when mites arrive. Under ratio harm no tested schedule protects the colony.
5. The mite clock is fast enough for an adiabatic reading, which is accurate to 7% except within one emergence time of brood onset and for about 55 days after brood ends at high kill. Exact monodromy is required near those switches.

**Recommendation.** Where monitoring is possible, use a triggered rule: sample $100V_P/N$ every 28 days, treat above 3 per 100, and do not impose a tight annual cap. Where only one or two treatments a year are possible, place them in late season (early September and October) rather than at the dates that minimise rare-mite growth, and keep a broodless winter pulse as background suppression. Do not choose a calendar schedule from the local invasion map alone. Caveats: harm strength and law are not calibrated, observation is assumed perfect, kill fractions and adult costs are assumed, and rankings change with introduction day.

**Limitations.** The model is deterministic and describes one isolated colony, with no drifting mites, swarming or virus dynamics. No harm value passes every field target (Table 2), and annual mite growth exceeds Martin's benchmark. Field forecasts would need growth and harm fitted jointly to colony time series, and the trigger should be retested with sampling error.

## References

- Khoury, D. S., Myerscough, M. R. and Barron, A. B. (2011). A quantitative model of honey bee colony population dynamics. *PLOS ONE* 6, e18491. [Article](https://doi.org/10.1371/journal.pone.0018491)
- Booton, R. D., Iwasa, Y., Marshall, J. A. R. and Childs, D. Z. (2017). Stress-mediated Allee effects can cause the sudden collapse of honey bee colonies. *Journal of Theoretical Biology* 420, 213–219. [Accepted manuscript](https://eprints.whiterose.ac.uk/id/eprint/114095/)
- Martin, S. (1998). A population model for the ectoparasitic mite *Varroa jacobsoni* in honey bee colonies. *Ecological Modelling* 109, 267–281. [Article](https://doi.org/10.1016/S0304-3800(98)00059-3)
- Saff, J. and Karamched, B. R. (2026). Navigating the delicate geometry of beehive mite infestation with optimal control. [arXiv v1](https://arxiv.org/abs/2609.16316v1)
- Martin, S. J. (2001). The role of *Varroa* and viral pathogens in the collapse of honeybee colonies: a modelling approach. *Journal of Applied Ecology* 38, 1082–1093. [Article](https://doi.org/10.1046/j.1365-2664.2001.00662.x)
- Gatien, P. and Currie, R. W. (2003). Timing of acaricide treatments for control of low-level populations of *Varroa destructor* and implications for colony performance of honey bees. *The Canadian Entomologist* 135, 749–763. [Article](https://doi.org/10.4039/n02-086)
- Genersch, E. et al. (2010). The German bee monitoring project. *Apidologie* 41, 332–352. [Article](https://doi.org/10.1051/apido/2010014)
- Fries, I., Imdorf, A. and Rosenkranz, P. (2006). Survival of mite infested honey bee colonies in a Nordic climate. *Apidologie* 37, 564–570. [Article](https://doi.org/10.1051/apido:2006031)
- Currie, R. W. and Gatien, P. (2006). Timing acaricide treatments to prevent *Varroa destructor* from causing economic damage to honey bee colonies. *The Canadian Entomologist* 138, 238–252. [Article](https://doi.org/10.4039/n05-024)
- Honey Bee Health Coalition (2022). *Tools for Varroa Management*, 8th ed. [Guide](https://honeybeehealthcoalition.org/wp-content/uploads/2022/08/HBHC-Guide_Varroa-Mgmt_8thEd-082422.pdf)
- van Dooremalen, C. et al. (2012). Winter survival of individual honey bees and honey bee colonies depends on level of *Varroa destructor* infestation. *PLOS ONE* 7, e36285. [Article](https://doi.org/10.1371/journal.pone.0036285)
- Al Toufailia, H., Scandian, L. and Ratnieks, F. L. W. (2015). Comparing application methods and doses of oxalic acid on the mortality of phoretic mites and their honey bee hosts. *Journal of Apicultural Research* 54, 108–120. [Article](https://doi.org/10.1080/00218839.2015.1106777)

Source access and the status of each parameter are recorded in the [reference audit](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/REFERENCE_AUDIT.md) and [parameter ledger](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/PARAMETER_PROVENANCE.md).

## Appendix: criteria map

| Brief criterion | Report section | Notebook |
|---|---|---|
| Scope in its own context | §1 | §0 |
| Variables, parameters, assumptions | §4 | §1 |
| Smallest model first, increasing complexity | §3 | §§2, 4–9 |
| Numerical implementation | §§3, 6 | §§3, 5, 7 |
| Characteristic units and scaling | §5 | §§2, 7, 13 |
| Fixed points, phase space, chaos | §§3, 7 | §§2, 4, 7 |
| Bifurcations and their parameters | §§3, 7 | §§4, 5, 7 |
| Ensemble sensitivity | §§8, 9 | §§8–11, including outcome definitions in §9 |
| Explaining results | §§7–9 | §12 |
| Justifying interventions | §§8, 10 | §§9, 12 |
| Diagrams: system, time evolution, phase space, bifurcation | Figures 1–11 | throughout |
| Animation and interactive plots | [GIF](https://github.com/YBX420/Modelling-and-simulation-Honeybee-Colony/blob/main/reproduction-py/outputs/figures/policy_comparison.gif) | four slider sections |
| Structured code, repository link | header | whole notebook |
| Referencing and calibration limits | References, §9 Table 2 | §§6, 14 |
