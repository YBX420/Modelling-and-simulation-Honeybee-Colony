# Referencing audit

Audited 6 November 2026 and updated 8 November 2026. This audit covers citation identity, claim scope,
measurement units and the source record. It is **not** a new full-text
review of every paper. The project literature notes holds the
earlier readings. Online publisher availability was not rechecked for every link.

## Model and calibration references

| Citation | Stable reference | Claim permitted by this track |
| --- | --- | --- |
| Khoury, Myerscough & Barron 2011 | [PLOS ONE 6:e18491](https://doi.org/10.1371/journal.pone.0018491) | H/F equations, baseline parameters and the reproduced mortality threshold |
| Booton et al. 2017 | [J. Theor. Biol. 420:213](https://doi.org/10.1016/j.jtbi.2017.03.009) | Eq. 7, Table 1, equilibria and stress fold; not proof of a fold after replacing its stress term |
| Martin 1998 | [Ecol. Modelling 109:267–281](https://doi.org/10.1016/S0304-3800(98)00059-3) | Growth, mortality, capped duration and residence-time context; gamma/nu reconstructed here are not printed constants |
| Saff & Karamched 2026 v1 | [arXiv:2609.16316v1](https://arxiv.org/abs/2609.16316v1) | Two mite compartments and coupling precedent; its Table 1 compression and coexistence discrepancy remain explicit |
| Chen et al. 2023 | [J. Math. Biol. 87:19](https://doi.org/10.1007/s00285-023-01952-2) | Saturating/ratio-form precedent; local text is the [v1 preprint](https://arxiv.org/abs/2306.13300v1), not claimed identical to the final article |
| Kang et al. 2016 | [Math. Biosci. 275:71–92](https://doi.org/10.1016/j.mbs.2016.02.012) | Mass-action structural precedent; no physical-unit coefficient imported here |
| Ratti, Kevan & Eberl 2015 | [BMB 77:1493–1520](https://doi.org/10.1007/s11538-015-0093-5) | Weak direct mite mortality and stronger virus pathway; optional trajectory fit not performed |
| Ratti, Kevan & Eberl 2017 | [BMB 79:1218–1253](https://doi.org/10.1007/s11538-017-0281-6) | Seasonal multi-state structure, not our fitted harm coefficient |
| Gatien & Currie 2003 | [Can. Entomol. 135:749–763](https://doi.org/10.4039/n02-086) | T1 summer ratio rise, winter decline and untreated survival |
| Currie & Gatien 2006 | [Can. Entomol. 138:238–252](https://doi.org/10.4039/n05-024) | >2/100 spring, >4/100 late August, >12/100 late fall; not the unsupported August 3/100 attribution |
| Genersch et al. 2010 | [Apidologie 41:332–352](https://doi.org/10.1051/apido/2010014) | October dose-response comparison and 6/100 context; not a universal deterministic threshold |
| Guzman-Novoa et al. 2010 | [Apidologie 41:443–450](https://doi.org/10.1051/apido/2009076) | Survivor/death-group counts; no claimed recommendation of a 3/100 rule |
| Fries, Imdorf & Rosenkranz 2006 | [Apidologie 37:564–570](https://doi.org/10.1051/apido:2006031) | 36–89 starting mites and third-winter loss; graph-read infestation values remain approximate |
| van Dooremalen et al. 2012 | [PLOS ONE 7:e36285](https://doi.org/10.1371/journal.pone.0036285) | Treatment-month outcomes; mite fall is not converted into wash infestation |
| Delaplane & Hood 1999 | [Apidologie 30:383–395](https://doi.org/10.1051/apido:19990504) | Ether-roll / total-count comparison, with detection-method caveat |
| Martin 2001 | [J. Appl. Ecol. 38:1082–1093](https://doi.org/10.1046/j.1365-2664.2001.00662.x) | Abstract-only DWV model lethality target; not observed universal mite-only mortality |
| Honey Bee Health Coalition 2022 | [Tools for Varroa Management, 8th edition](https://honeybeehealthcoalition.org/wp-content/uploads/2022/08/HBHC-Guide_Varroa-Mgmt_8thEd-082422.pdf) | Extension-guide colony-phase scenarios; calendar mapping is our assumption |

## Corrections applied

- Source-inherited parameters are distinguished from measured parameters in
  [PARAMETER_PROVENANCE.md](../PARAMETER_PROVENANCE.md).
- The effective harm coefficient is described as **tested against** field
  outcomes, not successfully field-calibrated: the joint interval is empty
  under the stated assumptions. The comparison is reproduced in the notebook's
  harm calibration (§6) and saved in [calibration.json](../outputs/cache/calibration.json).
- Mite measurements use 100 VP/N; broodless total counts can use VP+VR only
  when the reservoir is empty. Ether-roll correction ranges are not paired
  as though all extrema came from one colony.
- The 3/100 threshold remains a sensitivity value, not attributed to Currie
  or Guzman-Novoa. HBHC is identified as extension guidance and its phase-to-
  calendar mapping as a model choice.
- The annual-map chaos findings apply to the tested scenarios and follow-up
  windows.

The user confirmed that Python is approved for the assessment. The finite-load
treatment comparison (notebook §§8–11) is the main contribution of the model hierarchy.

## Repeated-treatment references

- The field work by Al Toufailia, Scandian and Ratnieks used broodless winter
  colonies. It provides context for high phoretic kill fractions, while
  the simulation separately varies efficacy, timing and brood protection.
  [Single-treatment trial](https://doi.org/10.1080/00218839.2015.1106777) ·
  [Repeat-treatment trial](https://doi.org/10.1080/00218839.2018.1454035)
- Martin's annual multiplier of approximately 12 is a comparison at a
  128-day brood season. Notebook §11 reports both the constant-colony result
  and the result along the healthy periodic bee orbit using the model's
  own seasonal switches.
- The existing HBHC summer and Currie August phoretic thresholds are
  overlaid as field references. Notebook §8 brackets changes in the simulated
  dip and recovery outcomes for the stated introduction phase, colony size
  and policy. Threshold and dwell times are model choices; notebook §9 tabulates
  outcomes under nine alternatives.
- The ensembles use paired biological draws and report direct adult
  losses and pulses per colony-year of observed follow-up. Wilson intervals
  describe the sampled scenarios. The excess seasonal growth relative to
  Martin's benchmark and the empty joint harm-fit interval limit the scope
  of policy rankings.
- The annual-map screen and longer Lyapunov estimates are separate results.
  The follow-up compares trajectory distances and exponents with fixed-point
  multipliers. The transcritical label requires evidence from positive-branch
  continuation and a local stability exchange at the winter invasion boundary.


## Assessment source recheck

The following checks support the replacement report. The rest of the ledger
records earlier project readings and retained context.

| Source consulted | What was checked |
| --- | --- |
| Khoury et al. (2011), publisher full text | Eclosion and recruitment equations, parameter scale and Eq. 6 mortality threshold. Table 1 reproduction uses the published model columns and a documented reconstruction of the calculation. [Full text](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0018491) |
| Booton et al. (2017), local copy of accepted manuscript | Eq. 7, Table 1 and the Fig. 3 baseline. The publisher DOI could not be fetched in this check. [Institutional copy](https://eprints.whiterose.ac.uk/id/eprint/114095/) |
| Martin (1998), article PDF mirror and publisher abstract | Worker capped duration of 11.75 days, summer/winter phoretic mortality estimates, 0.021/day during brood and twelvefold growth at 128 brood days. Inverse residence and effective offspring use our two-compartment model. [Article PDF mirror](https://citeseerx.ist.psu.edu/document?doi=f4ad685b8e663a3342c6e79543ff907a64d2f24b&repid=rep1&type=pdf) |
| Saff and Karamched (2026), v1 full text | Phoretic and reproductive states and the soft/harsh distinction. Their control and mortality model differs from our pulses and couplings. [Primary preprint](https://arxiv.org/abs/2609.16316v1) |
| Genersch et al. (2010) and Fries et al. (2006), article PDFs | The monitoring curve permits survival at high October load. The Gotland experiment introduced 36–89 mites and recorded high third-winter loss, with substantial survival and changes over later years. The project's all-survive/all-cross constraints are a coarse stress test against heterogeneous field outcomes. [Monitoring paper](https://doi.org/10.1051/apido/2010014) · [Gotland paper](https://doi.org/10.1051/apido:2006031) |
| Currie and Gatien (2006), Cambridge abstract and Currie's methods note | The late-August to early-September field reference is greater than 4 phoretic mites per 100 adult bees. The abstract identifies significant loss above 17 in late fall. The earlier ledger's above-12 pre-spring treatment statement comes from the earlier full-text reading. [Publisher record](https://doi.org/10.4039/n05-024) · [Author's extension note](https://capabees.com/shared/2013/02/varroathreshold.pdf) |
| Gatien and Currie (2003), Cambridge abstract | The abstract reports 28% lower abundance in untreated colonies over winter. The precise start and end dates and the summer growth comparison come from the earlier reading record. The observations concern mites per adult bee. [Publisher record](https://doi.org/10.4039/n02-086) |
| Van Dooremalen et al. (2012), local article PDF | July, August and September treatments compared with no treatment, with seasonal brood and winter survival outcomes. [Full text](https://doi.org/10.1371/journal.pone.0036285) |
| Al Toufailia, Scandian and Ratnieks (2015), article copy and abstract | High kill under specific broodless winter conditions. This supports the choice to explore high kill fractions. The 99% pulse and adult loss assumptions remain scenario choices. [Trial](https://doi.org/10.1080/00218839.2015.1106777) |
| Honey Bee Health Coalition (2022), local 8th-edition guide | The guide provides 2–3 mites per 100 adults as a general reference and varies thresholds with colony phase. The adaptive threshold and its 28-day sampling grid are simulation design choices. [Guide](https://honeybeehealthcoalition.org/wp-content/uploads/2022/08/HBHC-Guide_Varroa-Mgmt_8thEd-082422.pdf) |

The assessment [notebook](../honeybee_varroa.ipynb) and [checks](../outputs/checks.json)
link the source assumptions to the current evidence. The paired seasonal
anchor at 12 tests the consequences of changing the growth fit within
this model.

## 12 November uncertainty audit

The first sensitivity screen distinguishes parameter status from the evidence for its numerical range. [The executable specification](../sensitivity_ranges.json) stores both, including explicit not-run alternatives. No new field fitting is claimed.

- Khoury 2011: original w selected without a reported empirical fit; alpha motivated by earliest foraging, sigma chosen for a one-third reversal boundary.
- Booton 2017 Table 1: k, m and crowding gamma are author choices; phi is inactive when mu=0.
- Harbo 1986 and Allen/Jeffree 1956: brood production depends on bee population and resources; stock measurements do not directly give an adult-emergence saturation curve.
- Harbo 1993: bees per hive volume, brood output and adult-survival comparisons support crowding effects, not the specific gamma*N*H form or coefficient.
- Huang/Robinson 1996 and Leoncini et al. 2004: social inhibition and behavioral reversion evidence, not fitted coefficients for our linear recruitment law.
- Prado et al. 2020: 8.7/7.4 calendar-day foraging-stage means; reciprocal conversion to mortality is conditional on exponential survival.
- Martin 1998 Table 1: summer and winter mortality endpoints in round 1 are study means; residence and growth comparisons constrain gamma_m/nu jointly.
- Genersch 2010: roughly 50 percent winter loss above 20 mites/100; the old hard October comparison is a model stress test, not a deterministic empirical death boundary.
- MUST-B: public stage-specific and adult/management time series are a candidate for future joint fitting. Neither epsilon=0.6 nor day172 is presented as fitted.

The parameter ledger contains DOI links. [The first-round report](../outputs/sensitivity-round1/REPORT.md) and [raw result](../outputs/sensitivity-round1/results.json) preserve the design, exclusions, outcomes and numerical checks. Broader c intervals are declared exploratory unions of conflicting historical comparison targets.
