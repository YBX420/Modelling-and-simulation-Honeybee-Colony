"""Check that numbers quoted in report/submission.typ agree with the saved results.

Each check reads a value from outputs/ and confirms that the report quotes it
with the stated rounding. Run with: python -m pytest tests/test_report_numbers.py
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = (ROOT / "report" / "submission.typ").read_text(encoding="utf-8")
CACHE = ROOT / "outputs" / "cache"
CHECKS = json.loads((ROOT / "outputs" / "checks.json").read_text(encoding="utf-8"))["checks"]
LAWS = ("ratio", "mass_phoretic", "mass_action")


def cache(name):
    return json.loads((CACHE / f"{name}.json").read_text(encoding="utf-8"))


def check_value(name):
    return CHECKS[name]["actual"]


def quoted(text):
    assert text in REPORT, f"report does not quote {text!r}"


# ------------------------------------------------------------ policy table
def ensemble_rows():
    """Collapse count, dip count and treatments per year for each report row."""
    rows = {}
    summaries = cache("matched")["summary"] + cache("finite_fixed")["matched_summary"]
    names = {
        "A1/2%": "Monitor and treat, at most 1 a year",
        "F1/2%": "Calendar for suppression, day 105",
        "L1/2%": "Calendar for protection, day 281",
        "A2/2%": "Monitor and treat, at most 2 a year",
        "F2/2%": "Calendar for suppression, days 20 and 105",
        "L2/2%": "Calendar for protection, days 245 and 294",
        "A∞/2%": "Monitor and treat, no limit",
    }
    for row in summaries:
        if row["policy"] in names and row["phase"] == 125:
            collapses = round(row["collapse_fraction"] * row["n"])
            rows.setdefault(names[row["policy"]], {})[row["coupling"]] = (
                collapses, row["dip_count"], row["pulses_per_year"])
    learned = [r for r in cache("rl_policy")["rows"] if r["policy"] == "learned"]
    rows["Q-learning"] = {}
    for law in LAWS:
        sub = [r for r in learned if r["coupling"] == law]
        rate = sum(r["pulses"] for r in sub) / sum(r["years"] for r in sub)
        rows["Q-learning"][law] = (sum(r["collapse"] for r in sub), sum(r["dip"] for r in sub), rate)
    return rows


def table_rows():
    block = REPORT[REPORT.index("<tab:strategies>"):REPORT.index("<tab:policy>")]
    found = {}
    for line in block.splitlines():
        cells = [cell.strip("*") for cell in re.findall(r"\[([^\[\]]*)\]", line)]
        if len(cells) == 8 and cells[1].isdigit():
            found[cells[0]] = cells[1:]
    return found


@pytest.mark.parametrize("name", list(ensemble_rows()))
def test_policy_table_row(name):
    expected = ensemble_rows()[name]
    cells = table_rows()[name]
    counts = [str(v) for law in LAWS for v in expected[law][:2]]
    assert cells[:6] == counts, (name, cells, counts)
    rate = (expected["mass_phoretic"][2] + expected["mass_action"][2]) / 2
    assert cells[6] == f"{rate:.2f}", (name, cells[6], rate)


def test_q_learning_rates_in_text():
    rows = cache("rl_policy")["rows"]

    def rate(policy, law):
        sub = [r for r in rows if r["policy"] == policy and r["coupling"] == law]
        return sum(r["pulses"] for r in sub) / sum(r["years"] for r in sub)

    quoted(f"from {rate('triggered, uncapped', 'mass_phoretic'):.2f} to "
           f"{rate('learned', 'mass_phoretic'):.2f} under phoretic mass harm")
    quoted(f"from {rate('triggered, uncapped', 'mass_action'):.2f} to "
           f"{rate('learned', 'mass_action'):.2f} under mass action")
    quoted(f"({rate('learned', 'ratio'):.2f} versus {rate('triggered, uncapped', 'ratio'):.2f} per colony-year)")


# ------------------------------------------------------------ model stages
def test_stage_values():
    quoted(f"$N^* = {check_value('Khoury adults at m=0.24'):,.0f}$ adults")
    quoted(f"$m_c = {check_value('Khoury critical m'):.3f}$ per day")
    quoted(f"$mu = {check_value('Booton fold'):.1f}$ bees/day")
    quoted(f"$mu = {check_value('Seasonal Booton fold'):.1f}$ bees/day")
    quoted(f"approx {check_value('Constant-colony mite threshold'):,.0f} \"adults\"")


def test_invasion_values():
    kills = check_value("Winter critical kill percentages")
    quoted("a kill of {:.2f}%, {:.2f}% and {:.2f}%".format(*kills))
    rho = check_value("Winter phoretic-only multiplier at 99% kill and 183 days")
    quoted(f"gives $rho = {rho:.3f}$")
    quoted(f"($rho = {rho:.2f}$)")
    boundary = 100 * cache("dynamics")["winter_invasion_boundary"]
    quoted(f"For the 183-day season and day-20 treatment, the leading invasion multiplier "
           f"crosses $+1$ as kill falls through {boundary:.2f}%")


def test_lyapunov_counts():
    dynamics = cache("dynamics")
    quoted(f"A first screen of {dynamics['finite_exponents']} cases found positive exponents in "
           f"{dynamics['positive_finite_exponents']}")
    cases = dynamics["cases"]
    positive = [c for c in cases if c["selection"] == "positive_screen"]
    converged = sum(c["classification"] == "converging_to_fixed_point" for c in positive)
    controls = [c for c in cases if c["selection"] == "stable_control"]
    assert all(c["classification"] == "converging_to_fixed_point" for c in controls)
    quoted(f"{converged} of the {len(positive)} positive cases converged")
    quoted(f"the other {len(positive) - converged} stayed unresolved")
