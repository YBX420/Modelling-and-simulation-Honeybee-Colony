"""Scientific constraints and artifact consistency for the first uncertainty screen."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import sensitivity_round1 as sensitivity


@pytest.fixture(scope="module")
def design():
    return sensitivity.read_design(ROOT)


@pytest.mark.parametrize("period,capped_days,delta,rate", [
    (4, 11, .0045, .021), (11, 12.5, .0076, .025), (5, 11.75, .006, .021),
])
def test_linked_parameters_reproduce_growth_and_residence(design, period, capped_days, delta, rate):
    """The sampled coefficients must obey BOTH observed-time and growth constraints."""
    ns = sensitivity.load_model(ROOT)
    values = {**sensitivity.baseline(design), "period": period, "capped_days": capped_days,
              "delta": delta, "growth_rate": rate}
    model, _ = sensitivity.build_model(ns, values, design, "ratio")
    np.testing.assert_allclose(max(np.linalg.eigvals(model.matrix(25000)).real), rate, atol=1e-12)
    np.testing.assert_allclose(1 / (model.invasion * 25000 + model.delta), period, atol=1e-12)
    assert model.offspring > 1


def test_saved_screen_complete_and_current(design):
    result = sensitivity.read_result(ROOT)
    expected = sensitivity.make_cases(design)
    assert [r["id"] for r in result["records"]] == [c["id"] for c in expected]
    assert len([r for r in result["records"] if r["kind"] == "joint"]) == design["joint_draws"]
    assert any(r["status"] == "evaluated" and r["kind"] == "joint" for r in result["records"])
    assert result["numerical_verification"]["all_passed"]
    assert len(result["numerical_verification"]["comparisons"]) >= 24
    sensitivity.validate_run(result["records"], design)
    assert len(result["summary"]["definition_policy_summary"]) == 3 * 4 * 9


def test_documented_ranges_are_exact(design):
    appendix = ROOT / "sections" / "appendix_a_parameters" / "parameters.ipynb"
    notebook = json.loads(appendix.read_text(encoding="utf-8"))
    table = "\n".join("".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "markdown")
    ledger = (ROOT / "PARAMETER_PROVENANCE.md").read_text(encoding="utf-8")
    for parameter in design["parameters"]:
        for text in (table, ledger):
            row = next(line for line in text.splitlines() if line.startswith(f"| {parameter['symbol']} | **"))
            assert f"**{parameter['status']}**" in row
            assert parameter["basis"] in row
            if "values" in parameter:
                actual = list(map(float, row.split("|")[4].split(parameter["units"])[0].strip().split(",")))
                np.testing.assert_allclose(actual, parameter["values"])
            else:
                numbers = row.split("|")[4].split(" (")[0].strip().split("–")
                np.testing.assert_allclose(list(map(float, numbers)), [parameter["low"], parameter["high"]], rtol=1e-6)
    assert "proposed extension" in table and "not run" in table
