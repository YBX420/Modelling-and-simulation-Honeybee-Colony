# First uncertainty screen

This is a scenario sensitivity experiment, not a fit or a field forecast.

Seed: 20261112. Cases: 78; joint draws requested: 32; excluded references: 6. All exclusions and their parameter sets are retained in results.json.

## Joint scenarios

Counts describe the evaluated scenarios, not probabilities for real colonies.

| Harm law | Policy | Evaluated joint draws | Collapses | Dips | Median deficit days | Median pulses/colony-year |
|---|---|---:|---:|---:|---:|---:|
| ratio | untreated | 26 | 25 | 26 | 3438.50 | 0.00 |
| ratio | fixed_L2 | 26 | 23 | 25 | 3218.28 | 2.37 |
| ratio | adaptive_A2 | 26 | 12 | 15 | 814.67 | 2.10 |
| ratio | adaptive_uncapped | 26 | 6 | 11 | 0.00 | 2.75 |
| mass_phoretic | untreated | 26 | 19 | 26 | 3142.28 | 0.00 |
| mass_phoretic | fixed_L2 | 26 | 0 | 16 | 35.71 | 2.00 |
| mass_phoretic | adaptive_A2 | 26 | 2 | 12 | 0.00 | 2.00 |
| mass_phoretic | adaptive_uncapped | 26 | 0 | 8 | 0.00 | 2.05 |
| mass_action | untreated | 26 | 18 | 26 | 3238.78 | 0.00 |
| mass_action | fixed_L2 | 26 | 0 | 13 | 11.95 | 2.00 |
| mass_action | adaptive_A2 | 26 | 1 | 13 | 19.54 | 2.10 |
| mass_action | adaptive_uncapped | 26 | 0 | 8 | 0.00 | 2.10 |

## One-factor screening

For each factor, report the largest low/reference/high deficit-day span across the three harm laws and four policies. These are range-dependent effects, not Sobol indices.

| Factor | Evaluated/requested nonreference levels | Maximum deficit-day span | Comparisons with changed collapse | Comparisons with changed dip |
|---|---:|---:|---:|---:|
| phase | 3/3 | 3535.89 | 4 | 4 |
| load | 2/2 | 3525.48 | 3 | 2 |
| L | 2/2 | 3496.89 | 7 | 6 |
| psi | 2/2 | 3494.91 | 3 | 1 |
| w | 2/2 | 3475.51 | 6 | 4 |
| sigma | 2/2 | 3472.26 | 3 | 0 |
| period | 2/2 | 3466.69 | 3 | 2 |
| brood_days | 1/1 | 3464.42 | 3 | 4 |
| m | 2/2 | 3462.58 | 3 | 1 |
| eps | 2/2 | 3462.58 | 4 | 4 |
| gamma | 2/2 | 3434.55 | 3 | 1 |
| alpha | 2/2 | 3395.56 | 4 | 2 |
| interval | 2/2 | 3344.26 | 1 | 1 |
| harm_position | 2/2 | 3328.96 | 1 | 0 |
| spacing | 2/2 | 3275.72 | 1 | 1 |
| growth_rate | 1/1 | 209.81 | 0 | 0 |
| efficacy | 2/2 | 198.71 | 0 | 1 |
| capped_days | 2/2 | 118.12 | 0 | 1 |
| delta_w | 2/2 | 66.53 | 0 | 0 |
| delta | 2/2 | 30.06 | 0 | 0 |
| loss | 2/2 | 9.58 | 0 | 0 |
| k | 2/2 | 0.86 | 0 | 0 |
| trigger | 2/2 | 0.00 | 0 | 0 |

## Interpretation and limits

- U/R/D labels and the provenance of every endpoint are in sensitivity_ranges.json and PARAMETER_PROVENANCE.md. Uniform or log-uniform coverage is a numerical design, not an empirical distribution.
- Biological parameters alter the initial mite-free seasonal orbit. Each infected policy pair shares identical four-state initial counts; uninfected controls are retained. Draws without a positive closed reference are explicitly excluded, so joint results are conditional on that viability screen.
- Fixed treatment dates 245/294 are retained without re-optimisation. Adaptive A2 has the same annual cap; uncapped treatment can spend more pulses. No unconditional best-policy claim follows.
- Adult-deficit days integrate max(0,1-N/1000); after numerical extinction the remainder counts as full deficit. Integration uses sampled population (2 days, plus switch/pulse boundaries); minima are sampled, while threshold crossings use dense-output roots.
- The round-1 growth anchor is exactly fitted to five phoretic days and r=0.021/day. It differs slightly from the original rounded gamma_m=8e-6, nu=1.42; the original model and historical caches remain unchanged.
- Nine dip definitions are scored on each trajectory; per-definition counts are saved under definition_policy_summary. Recovery duration, horizon and brood-killing structural alternatives remain fixed/not run as explicitly listed in the design.
- Joint Spearman associations are exploratory marginal associations in a small sample, saved in JSON. They are not causal effects, significance tests or variance decompositions.
- The broad harm bands are scenario envelopes; historical hard October constraints are not empirical certainty of collapse. Perfect infestation observations, no immigration, and a separate effective brood window remain structural limitations.

## Verification

Completed numerical comparisons: 36. Tighter rtol=1e-9 and one-day output sampling must preserve all nine outcome classes, collapse times within 0.5 day and deficit integrals within 1 day.

## Files

- [Parameter marks, ranges and source caveats](../../PARAMETER_PROVENANCE.md)
- [Executable range specification](../../sensitivity_ranges.json)
- [All cases, outcomes and verification records](results.json)
- [Range-dependent effects figure](oat_screen.png)

## Reproduce

```powershell
python sensitivity_round1.py --workers 4
```

The CLI reads only model definitions from honeybee_varroa.ipynb. In the notebook, section 15 displays this result by default; set BEE_RUN_UNCERTAINTY=1 to recompute. Existing cached/full historical experiments are a separate switch.
