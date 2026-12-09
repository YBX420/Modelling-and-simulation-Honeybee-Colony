# Assessment evidence

The module assessment brief lists the module criteria. Python is the approved notebook language for this project. Report sections refer to [REPORT.md](../report/REPORT.md); its appendix maps each criterion to a section.

| Criterion | Report | Notebook and outputs |
|---|---|---|
| Scope in its own context | §1 Problem and scope | [Notebook §0](../honeybee_varroa.ipynb) |
| Variables, parameters and assumptions | §4 Variables, parameters and assumptions | [Notebook §1](../honeybee_varroa.ipynb) and [parameter ledger](../PARAMETER_PROVENANCE.md) |
| Model hierarchy, smallest model first | §3 Model ladder | [Notebook §§2, 4–9](../honeybee_varroa.ipynb) and [system diagram](../outputs/figures/system_diagram.png) |
| Numerical implementation | §§2, 6 | [Notebook §§3, 5, 7](../honeybee_varroa.ipynb) |
| Characteristic units, scaling and multi-scale structure | §5 Scales and multi-scale structure | [Notebook §§2, 7, 13](../honeybee_varroa.ipynb) and [adiabatic check](../outputs/figures/adiabatic.png) |
| Accuracy, stability and computational cost | §6 Accuracy, stability and cost | [Notebook §§3, 13](../honeybee_varroa.ipynb), [solver verification with round-off floor](../outputs/figures/solver_verification.png) and [numerical checks](../outputs/checks.json) |
| Fixed points, phase space and bifurcations | §§3, 7 | [Phase portrait, fold and hysteresis](../outputs/figures/booton_phase.png), [Khoury transcritical](../outputs/figures/khoury.png), [annual return map](../outputs/figures/return_map.png) and [transcritical branch](../outputs/figures/transcritical.png) |
| Chaos and Lyapunov exponents | §7 Invasion threshold, bifurcations and chaos screen | [Notebook §7](../honeybee_varroa.ipynb), [Lyapunov follow-up](../outputs/figures/lyapunov.png), [annual-map screen](../outputs/figures/return_map.png) and [cobweb](../outputs/figures/poincare.png) |
| Parameter and initial-condition sensitivity | §§8–9 | [Notebook §§8–11](../honeybee_varroa.ipynb), [outcome regions](../outputs/figures/basins.png), [introduction day](../outputs/figures/introduction_day.png) and the outcome-definition table in notebook §9 (500/1,000/2,000 adults × 0/14/30 days) |
| Intervention and design interpretation | §8 Treatment as a design problem, §10 Conclusions and recommendation | [Notebook §§9, 12](../honeybee_varroa.ipynb), [counterexample](../outputs/figures/counterexample.png), [budget trade-offs](../outputs/figures/matched_budget.png) and suppression- versus protection-optimised fixed schedules ([cache](../outputs/cache/finite_fixed.json)) |
| Graphical communication and interactive exploration | Figures 1–12 | [Four slider sections](../honeybee_varroa.ipynb) and [comparison animation](../outputs/figures/policy_comparison.gif) |
| Source quality and calibration limits | §9 Table 2, §10, References | [Reference audit](REFERENCE_AUDIT.md), harm calibration in notebook §6 ([data](../outputs/cache/calibration.json), [figure](../outputs/figures/calibration.png)) and [growth sensitivity](../outputs/figures/growth_multiplier.png) |
| Reproducibility | header links, §6 | [README](../README.md), [run caches](../outputs/cache/) with settings checks and code fingerprints, recomputation and solver-tolerance checks in notebook §13, and [notebook test](../tests/test_notebook.py) |
