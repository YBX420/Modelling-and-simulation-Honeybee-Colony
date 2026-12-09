"""Execute the submission notebook from a fresh, isolated Python kernel."""
import json
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "honeybee_varroa.ipynb"


def test_cached_notebook(tmp_path, monkeypatch):
    monkeypatch.setenv("BEE_RUN_HEAVY", "cached")
    monkeypatch.setenv("BEE_SKIP_WIDGETS", "1")
    monkeypatch.setenv("BEE_WORKERS", "1")
    monkeypatch.setenv("BEE_OUTPUTS", str(tmp_path))
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("JUPYTER_RUNTIME_DIR", str(tmp_path / "runtime"))
    monkeypatch.setenv("IPYTHONDIR", str(tmp_path / "ipython"))
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "matplotlib"))
    notebook = nbformat.read(NOTEBOOK, as_version=4)
    started = time.monotonic()
    client = NotebookClient(notebook, timeout=180, kernel_name="python3",
                            resources={"metadata": {"path": str(ROOT)}})
    client.create_kernel_manager()
    # Use the same interpreter as pytest, even if another Python kernel is installed.
    client.km.kernel_spec.argv = [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"]
    client.execute()
    data = json.loads((tmp_path / "checks.json").read_text(encoding="utf-8"))
    failed = {name: row for name, row in data["checks"].items() if not row["passed"]}
    assert not failed, failed
    assert time.monotonic() - started < 600, "Cached notebook took more than ten minutes"
    for figure in ("booton_phase", "invasion_explorer", "finite_explorer", "mite_harm",
                   "basins", "ensemble", "matched_budget", "introduction_day", "growth_multiplier",
                   "solver_verification", "adiabatic", "calibration", "return_map", "khoury",
                   "invasion", "transcritical", "counterexample", "healthy_load"):
        assert (tmp_path / "figures" / f"{figure}.png").is_file(), figure
