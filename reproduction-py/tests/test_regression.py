"""Check the saved numerical anchors independently of the notebook's targets."""
import json
from pathlib import Path

import numpy as np
import pytest

CHECKS = Path(__file__).resolve().parents[1] / "outputs" / "checks.json"
ANCHORS = [
    ("Khoury critical m", .355, .001),
    ("Khoury adults at m=0.24", 8458, 1),
    ("Booton fold", 287.72, .01),
    ("Booton stable point at 150", [21643, 8380], 2),
    ("Booton saddle at 150", [2927, 1064], 2),
    ("Seasonal Booton fold", 131.72, .05),
    ("Constant-colony mite threshold", 1786, 1),
    ("RK4 order on last halving", 4.05, .25),
    ("Winter critical kill percentages", [95., 97.65, 98.88], .02),
    ("Winter phoretic-only multiplier at 99% kill and 183 days", .892409, .002),
    ("Diagnostic multiplier with 99% kill in both mite compartments", .872, .002),
    ("Scaled seasonal endpoint", 0, .001),
    ("October-only ratio harm interval", [.1002, .1822], .002),
    ("October-only mass-action harm interval", [1.478, 2.687], .01),
    ("Recomputed matched draws: largest collapse-day difference", 0, .5),
    ("Tighter LSODA settings: largest collapse-day difference", 0, 1.),
]


@pytest.fixture(scope="module")
def checks():
    return json.loads(CHECKS.read_text(encoding="utf-8"))["checks"]


@pytest.mark.parametrize("name, expected, tolerance", ANCHORS, ids=[row[0] for row in ANCHORS])
def test_anchor(checks, name, expected, tolerance):
    actual = checks[name]["actual"]
    np.testing.assert_allclose(actual, expected, atol=tolerance, rtol=0, err_msg=name)


def test_internal_checks(checks):
    assert checks["All four classes represented"]["actual"]
    assert checks["Collapse preserves earlier recovery"]["passed"]
    assert checks["Recomputed matched draws reproduce cached outcome classes"]["actual"]
    assert checks["Tighter LSODA settings keep every outcome class"]["actual"]
    assert all(result["passed"] for result in checks.values())
