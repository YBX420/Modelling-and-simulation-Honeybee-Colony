# Parameter ledger

This ledger lists every scalar in the submitted model and its source. **Inherited** means a value is traceable to a published model, not that it was measured in the field. **Fitted** means it is reconstructed here from a stated growth or residence target. **Assumed** means a scenario or normalisation choice. The [shared model](colony_model.py) defines the equations. [Appendix A](sections/appendix_a_parameters/parameters.ipynb) lists the inputs used in the notebooks.

## Adult bees

| Scalar | Value | Class | Source and limitation |
| --- | --- | --- | --- |
| L_0 | 2,000 bees/day | inherited, U | Nonseasonal capacity in Khoury; annual-mean capacity after seasonal modulation. At epsilon=0.6 the peak capacity is 3,200, minimum 800; actual emergence is L(t)N/(w+N). |
| w | 27,000 bees | inherited, U | Khoury selects this half-saturation scale; no empirical fit is reported. Not a maximum population. |
| α | 0.25/day | inherited | Khoury; secondary biological source |
| σ | 0.75/day | inherited | Khoury's social inhibition |
| m | 0.24/day (Khoury stage), 0.1/day (later stages) | inherited | Khoury; Booton's smaller value for the stress and mite stages |
| k | 0.1 bees | inherited | Booton recruitment offset |
| φ | 0.402 bees | inherited | Booton stress offset; inactive once μ = 0 in the mite stages |
| γ (crowding) | 10⁻⁷ per bee per day | inherited | Booton Table 1 |
| μ | Varied; 0 in the mite stages | assumed | Booton stress; replaced by mite-associated harm in the mite stages |
| ε | 0.6 | assumed | Seasonal amplitude of eclosion |
| ψ | Day 172 | assumed | Day of peak eclosion |

## Mites

| Scalar | Value | Class | Source and limitation |
| --- | --- | --- | --- |
| s_e | 1/11.75 per day | inherited | Martin 1998 worker capped duration |
| δ | 0.006/day | inherited | Martin 1998 summer phoretic mortality |
| δ_w | 0.002/day | inherited | Martin 1998 winter mortality; approximate Gatien and Currie 2003 cross-check |
| γ_m (invasion) | 8×10⁻⁶ per bee per day (reference); per-draw fit in ensembles | fitted | Residence-time reconstruction; not a constant printed by Martin |
| ν (effective offspring) | 1.42 (reference); per-draw fit in ensembles | fitted | Net-growth reconstruction; emerging females including the mother |
| Brood window | Days 105–288 (183 days) for analysis and calibration; 128–183 days centred on day 196.5 in sweeps and ensembles | assumed | Mid-April to mid-October source context; Martin's 128-day comparison |
| c | Scenario band per coupling | assumed | See the harm calibration below |
| N_ref | 25,000 adults | assumed | Normalisation of the two mass couplings |
| f_ref | 0.35 | assumed | Total-mite mass-action normalisation; not a measured phoretic fraction |

### Reference and per-draw growth parameters

The rounded reference values γ_m = 8×10⁻⁶ and ν = 1.42 are used in the analysis sections (invasion threshold, annual multipliers, figures). Each ensemble draw instead samples a phoretic residence time of 4–11 days. `fitted_growth()` then solves the characteristic polynomial exactly, so that the dominant constant-colony growth rate is 0.021/day at 25,000 adults:

- invasion: a = 1/residence − δ and γ_m = a / 25,000;
- offspring: ν = (r + a + δ)(r + s_e) / (s_e a), with r = 0.021.

This rate comes from Martin (1998). Along the healthy seasonal orbit, summer colonies above 25,000 adults and the long brood season raise the annual multiplier to 20–87, against Martin's 12 at 128 brood days. §11 of the notebook tests a paired alternative anchored to 12.

### Parameter counts

For the ratio model, 10 of 17 active scalars are inherited (58.8%), 2 are fitted (11.8%) and 5 are assumed (29.4%). For the total-mite mass-action model the figures are 10/19 inherited (52.6%), 2/19 fitted (10.5%) and 7/19 assumed (36.8%). The normalisation constants are excluded from the ratio count because that model does not use them, and φ is excluded because μ = 0. The inherited bee coefficients include constants chosen by the original authors, so these shares are not proportions of empirically identified parameters.

## Harm calibration

The notebook's harm calibration (§6, [calibration cache](outputs/cache/calibration.json)) tests each coupling against late-October survival at ≤11 mites/100 (Gatien and Currie 2003) and collapse at ≥20/100 (Currie and Gatien 2006; Genersch et al. 2010). It then checks the resulting interval against autumn-total lethality (Martin 2001, a model result) and Gotland's third-winter losses (Fries et al. 2006).

| Coupling | October-only interval | Ensemble scenario band | Status |
| --- | --- | --- | --- |
| Ratio | ≈0.100–0.182 | 0.100–0.182 | October interval, rounded |
| Total-mite mass action | ≈1.48–2.69 | 1.48–2.69 | October interval, rounded |
| Phoretic mass | ≈0.52–0.95 | 0.100–0.182 | Matched to ratio harm at 25,000 adults, **not** fitted; milder than its own October interval |

These hard October targets are historical model stress tests, not a literal calibration to certain field death: Genersch reports about 50% winter loss above 20 mites/100, including survivors at higher load.

No single value of c satisfies every target. The autumn totals need c two to three times above the October interval, and seeded Gotland colonies collapse one winter early. Harm is therefore a scenario band, not a calibrated parameter.

## Treatment and observation

| Input | Value or range | Basis |
| --- | --- | --- |
| Phoretic kill per pulse | 0–1 in maps; 0.99 in fixed examples; 0.95 ± 0.05 in ensembles | Broodless oxalic-acid trials report 93–95% (January trial) and 97.6–99.6% (repeat study). These efficacies are specific to those studies |
| Brood kill | Harsh pulse only (same fraction as phoretic) | Scenario choice |
| Direct adult loss per pulse | 0, 1, 2 or 5% | Scenario choice; harsh pays 5% |
| Adaptive trigger | 3 phoretic mites/100 adults (1–4 in the factorial sweep) | Honey Bee Health Coalition 2022 guidance used as a scenario; Currie's 4/100 is a reference line |
| Sampling interval | 28 days (14, 28 and 56 in the sweep) | Design choice; samples fall on days 0, 28, …, 364 of each calendar year |
| Cap and spacing | At most 1, 2, 3 or unlimited pulses per calendar year; 28-day minimum spacing | Design choice |
| Invasion-optimised fixed days | Day 105 (one pulse); days 20 and 105 (two) | Minimise the mean rare-mite annual multiplier at 95% kill over the 128, 155.5 and 183-day seasons (`best_fixed_days`) |
| Protection-optimised fixed days | From `search_protection_days` ([cache](outputs/cache/finite_fixed.json)) | Minimise mean collapse plus dip fraction at day-125 introduction on 64 training draws (seed 20261107), separate from the evaluation draws |

**Observation assumption.** The adaptive rule reads the true phoretic infestation 100·V_P/N without sampling error, and inspections cost nothing in adults or effort. Reported treatment effort counts pulses and direct adult losses. Inspections per year are shown separately (14 per calendar year at a 28-day interval). A real wash or roll sample of about 300 bees would add binomial error, which this deterministic model omits.

## Finite-load outcomes and ensembles

| Input | Value | Basis |
| --- | --- | --- |
| Primary dip | ≥14 continuous days below 1,000 adults | Operational choice; sensitivity at 500/1,000/2,000 adults and 0/14/30 days in the notebook |
| Recovery | ≥30 continuous days above 1,000 adults after a dip | Operational choice |
| Collapse | One-adult floor | Numerical floor; a separate marker records the first crossing below 100 adults |
| Horizon | Ten years from introduction | Design choice |
| Introduction | Day 125 (main); days 35, 125, 200 and 280 (phase sensitivity) | Design choice |
| Latin hypercube dimensions | Harm position in band, residence 4–11 days, efficacy offset ±0.05, brood 128–183 days, load 0.5–40/100 | Seed 20261106 for evaluation draws |
| Solver | LSODA, rtol 10⁻⁷, maximum step 14 days, 2-day sampling | Checked against rtol 10⁻⁹ and a 7-day step in §13 |

## Seasonal exposure experiment

The exposure experiment varies duration, integrated hazard and onset phase. Each run starts from the healthy orbit and is compared with a matched unexposed trajectory. The grid values are scenario choices. [Seasonal timing data](outputs/cache/timing.json)

## Paired seasonal-growth sensitivity

The ensemble baseline fits the constant-colony dominant eigenvalue to 0.021/day at 25,000 adults for each residence draw. The alternative holds invasion, emergence and mortality fixed, and solves for the effective offspring number that gives a rare-mite annual multiplier of 12 along the healthy seasonal orbit with 128 brood days centred at day 196.5. The 12 is a model prediction in Martin (1998, §3.1 and Fig. 3).

The growth experiment takes the second draw from each block of four after sorting the 256 Latin hypercube draws by brood duration. Each pair shares the initial state, harm coefficient and policy settings. [Martin 1998](https://doi.org/10.1016/S0304-3800(98)00059-3) · [Growth experiment](outputs/cache/growth.json)


## Parameter uncertainty and scan contract

**U** = unresolved; **R** = evidence-constrained, often conditional on conversion assumptions; **D** = design choice; **N** = normalisation; **I** = inactive. A parameter mark does not certify its endpoints: the range-basis column distinguishes reported observations from our exploration choices. Ranges are not confidence intervals.

The authoritative executable specification is [sensitivity_ranges.json](sensitivity_ranges.json). Its reason/source fields explain every endpoint; the evidence links below give source limitations. This first screen leaves the historical baseline and caches unchanged. [Appendix F](sections/appendix_f_further_sensitivity_tests/further_sensitivity.ipynb) shows the joint results and links to the full screen.

| Symbol | Mark | Reference | Round-1 range | Range basis |
|---|---|---:|---|---|
| L_0 | **U** | 2000 | 1000–3000 (linear) bees/day | exploratory |
| w | **U** | 27000 | 13500–54000 (log) bees | exploratory |
| alpha | **U** | 0.25 | 0.125–0.5 (log) 1/day | exploratory |
| sigma | **U** | 0.75 | 0.375–1.5 (log) 1/day | exploratory |
| m | **R** | 0.1 | 0.1149425–0.1351351 (linear) 1/day | literature-informed conversion |
| k | **U** | 0.1 | 0.01–1 (log) bees | exploratory |
| gamma (crowding) | **U** | 1e-7 | 0–4e-7 (linear) 1/(bee day) | exploratory |
| epsilon (seasonal amplitude) | **U** | 0.6 | 0.2–1 (linear) dimensionless | exploratory |
| psi | **U** | 172 | 142–202 (linear) day of year (Jan 1 = 0) | exploratory |
| 1/s_e | **R** | 11.75 | 11–12.5 (linear) days | exploratory around literature anchor |
| delta | **R** | 0.006 | 0.0045–0.0076 (linear) 1/day | published study-mean envelope |
| delta_w | **R** | 0.002 | 0.0012–0.0041 (linear) 1/day | published study-mean envelope |
| tau_P | **R** | 5 | 4–11 (linear) days | literature-informed exploration |
| r | **R** | 0.021 | 0.021–0.025 (linear) 1/day | literature comparison envelope |
| B | **D** | 183 | 128–183 (linear) days | model comparison and design |
| c (per coupling) | **U** | per harm law | 0–1 (linear) position within a coupling-specific interval | exploratory |
| p_P | **R** | 0.95 | 0.9–0.99 (linear) fraction per pulse | exploratory around condition-specific trials |
| ell | **U** | 0.02 | 0–0.05 (linear) fraction per pulse | exploratory |
| I_0 | **D** | 5 | 0.5–40 (log) phoretic mites/100 adults | exploratory |
| t_intro | **D** | 125 | 35, 125, 200, 280 day of year | design |
| I_trigger | **D** | 3 | 1–4 (linear) phoretic mites/100 adults | design informed by guidance |
| Delta t_sample | **D** | 28 | 14, 28, 56 days | design |
| Delta t_min | **D** | 28 | 0, 28, 56 days | design |

The c position maps to a separate physical interval for each law (units under separate bee/mite counts: bee/(mite day)):

- **ratio**: c=0.14678; exploratory interval 0.1–0.4.
- **mass_phoretic**: c=0.14678; exploratory interval 0.1–0.95.
- **mass_action**: c=2.085; exploratory interval 1.48–5.85.

The phoretic mass interval now includes its own October comparison interval; the historical band 0.100–0.182 remains in the earlier experiments. The broader bands are deliberately exploratory: field winter-loss risks do not imply certain collapse above 20 mites/100 bees.

**Linked quantities.** Gamma_m and nu are derived together from residence, net growth, emergence and summer mortality. The exact five-day/r=0.021 anchor gives gamma_m=7.76e-6 and nu=1.42026675, including the surviving mother. The original rounded reference 8e-6/1.42 is retained in earlier sections.

**Seasonal meaning.** In L(t)=L_0[1+epsilon*cos(2*pi*(t-psi)/365)], L_0 is mean eclosion capacity, so the existing 2000/0.6 setting has peak 3200 and minimum 800 bees/day. Actual emergence is E=L(t)*N/(w+N). The capacity peak is not necessarily the E(t) peak, and it is not the queen egg-laying peak without a development lag. The effective mite-breeding window is still specified independently.

**Remaining inputs and scope**

| Input | Mark | Declared range / fixed value | Coverage |
|---|---|---|---|
| mu | **D** | 0 in this mite screen; historical stress example 0-350 bees/day is separate | fixed |
| phi | **I** | 0.402 bees; proposed separate stress check 0.0402-4.02 | not run: inactive |
| N_ref | **N** | 25000 adults, fixed | fixed |
| f_ref | **N** | 0.35, fixed | fixed |
| p_R | **D** | 0 for round 1; p_R=p_P for the separate harsh structural scenario | fixed; harsh alternative not run |
| annual cap | **D** | 2 or unlimited in round 1; 1 and 3 in existing sweeps | round1 policy contrast |
| fixed treatment days | **D** | 245 and 294, fixed | fixed |
| dip threshold and duration | **D** | 500/1000/2000 adults; 0/14/30 continuous days | round1 |
| recovery duration | **D** | 30 days fixed; proposed extension 14/30/60 | fixed; extension not run |
| collapse floor | **D** | 1 adult, fixed | fixed |
| follow-up | **D** | 10 years, fixed; proposed extension 5/10/20 | fixed; extension not run |
| calendar period | **D** | 365 days, fixed | fixed |
| initial colony size multiplier | **D** | 1.0 of the parameter-specific mite-free cycle; proposed extension 0.25-1.5 | fixed; extension not run |
| external-exposure onset, duration and integrated hazard | **D** | Earlier experiment: onset 0-360 by 15 days, duration 14/90/365 days, integrated hazard 0/96 | historical experiment; not rerun here |
| external-exposure density scale and recruitment factor | **D** | Default 0 (density modifier off; no recruitment matching) | inactive; not run |
| solver controls | **D** | LSODA rtol 1e-7, max step 14 days, output sample 2 days; verification rtol 1e-9/sample 1 day | round1 verification |

State variables H, F, V_P, V_R are not scalar coefficients; initial uncertainty is represented by the introduction date/load and the parameter-specific closed mite-free orbit. Derived R, S, a and b are computed, not independently sampled. Numerical tolerances are verification controls, not biological uncertainty.

## Evidence links for the uncertainty audit

- [Khoury 2011, model definition and Figure 2](https://doi.org/10.1371/journal.pone.0018491): w selected; alpha motivated by earliest foraging; sigma chosen for the one-third reversion boundary.
- [Booton 2017, Table 1](https://doi.org/10.1016/j.jtbi.2017.03.009): k arbitrary, m chosen small, gamma chosen very small; phi cites prior work without re-estimation here.
- [Harbo 1986](https://doi.org/10.1080/00218839.1986.11100687) and [Allen and Jeffree 1956](https://doi.org/10.1111/j.1744-7348.1956.tb02164.x): size and food effects on brood; not a fitted w for our emergence equation.
- [Huang and Robinson 1996](https://doi.org/10.1007/s002650050276) and [Leoncini et al. 2004](https://doi.org/10.1073/pnas.0407652101): social inhibition mechanisms; not estimates of alpha=0.25 and sigma=0.75 in our linear rate.
- [Harbo 1993](https://doi.org/10.1093/jee/86.6.1672): crowding varies with bees per hive volume; adult-survival evidence does not identify gamma*N*H or H-only losses.
- [Prado et al. 2020](https://doi.org/10.1098/rsos.200998): 8.7/7.4 calendar-day mean foraging stages; reciprocal conversion assumes constant hazard. Active-foraging-day hazard is a different time scale.
- [Martin 1998](https://doi.org/10.1016/S0304-3800(98)00059-3): sealed duration, phoretic mortality study means, residence and net-growth comparisons; not printed values for our gamma_m/nu.
- [Al Toufailia et al. 2015](https://doi.org/10.1080/00218839.2015.1106777): condition-specific broodless treatment efficacy, not a universal pulse efficacy or adult-loss fraction.
- [Genersch et al. 2010](https://doi.org/10.1051/apido/2010014): probabilistic winter-loss relationship.
- [MUST-B report](https://doi.org/10.2903/sp.efsa.2021.EN-6695), [public field data](https://zenodo.org/records/4953762): future joint seasonal/colony fitting source; not yet fitted here.

The first round uses published information already audited for this branch and the accompanying source review. Published study-mean envelopes are not confidence bounds; our range expansions are explicitly tagged exploratory.

### Broad harm-envelope endpoints for round 1

- **ratio (0.1-0.4)**: Lower 0.1 from the historical October comparison, upper 0.4 from the model-based autumn-total lethality comparison (Martin 2001, 10.1046/j.1365-2664.2001.00662.x); union envelope is our design, not an empirical fit.
- **mass_phoretic (0.1-0.95)**: Lower 0.1 from the historical ratio-matching scenario, upper 0.95 from its own October comparison; combining them is our exploration envelope.
- **mass_action (1.48-5.85)**: Lower 1.48 from the historical October comparison, upper 5.85 from the Martin-2001 model-based autumn-total comparison; union envelope is our design.
