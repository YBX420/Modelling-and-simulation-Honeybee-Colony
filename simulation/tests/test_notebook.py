"""Check the report reading order, isolated notebook execution and full reproduction workflow."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import nbformat
from nbclient import NotebookClient
import pytest

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "honeybee_varroa.ipynb"
CHAPTERS = sorted((ROOT / "sections").glob("*/*.ipynb"))


def test_reading_order_and_links():
    index = nbformat.read(INDEX, as_version=4)
    assert all(cell.cell_type == "markdown" for cell in index.cells)
    links = re.findall(r"\]\((sections/[^)]+\.ipynb)\)", index.cells[0].source)
    assert [ROOT / link for link in links] == CHAPTERS

    report = (ROOT / "report" / "submission.typ").read_text(encoding="utf-8")
    expected = re.findall(r"^= (.+?) <(?:sec|app):[^>]+>$", report, re.MULTILINE)
    titles = []
    for path in [INDEX, *CHAPTERS]:
        book = nbformat.read(path, as_version=4)
        nbformat.validate(book)
        heading = book.cells[0].source.splitlines()[0]
        match = re.fullmatch(r"# (?:\d+|Appendix [A-G])\. (.+)", heading)
        if match:
            titles.append(match[1])
        for cell in book.cells:
            if cell.cell_type == "markdown":
                for link in re.findall(r"\]\(([^)]+)\)", cell.source):
                    if "://" not in link and not link.startswith("#"):
                        assert (path.parent / link).exists(), (path.name, link)
    assert titles == expected


@pytest.mark.parametrize("path", CHAPTERS, ids=lambda p: p.stem)
def test_independent_chapter(path, tmp_path, monkeypatch):
    book = nbformat.read(path, as_version=4)
    if not any(cell.cell_type == "code" for cell in book.cells):
        assert all(cell.source.strip() for cell in book.cells)
        return
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("IPYTHONDIR", str(tmp_path / "ipython"))
    monkeypatch.setenv("JUPYTER_RUNTIME_DIR", str(tmp_path / "runtime"))
    monkeypatch.delenv("PYTHONPATH", raising=False)
    client = NotebookClient(book, timeout=180, kernel_name="python3",
                            resources={"metadata": {"path": str(path.parent)}})
    client.create_kernel_manager()
    client.km.kernel_spec.argv = [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"]
    client.execute()
    assert all(cell.execution_count is not None for cell in book.cells if cell.cell_type == "code")


def test_cached_experiments(tmp_path):
    env = {**os.environ, "BEE_RUN_HEAVY": "cached", "BEE_RUN_EXTENSIONS": "cached",
           "BEE_RUN_UNCERTAINTY": "0", "BEE_SKIP_WIDGETS": "1", "BEE_WORKERS": "1",
           "BEE_OUTPUTS": str(tmp_path), "MPLBACKEND": "Agg"}
    subprocess.run([sys.executable, str(ROOT / "run_experiments.py")], cwd=tmp_path,
                   env=env, check=True, timeout=600)
    data = json.loads((tmp_path / "checks.json").read_text(encoding="utf-8"))
    assert data["checks"]
    assert all(row["passed"] for row in data["checks"].values())
    for figure in ("booton_phase", "invasion_explorer", "finite_explorer", "mite_harm",
                   "basins", "ensemble", "matched_budget", "introduction_day", "growth_multiplier",
                   "solver_verification", "adiabatic", "calibration", "return_map", "khoury",
                   "invasion", "transcritical", "counterexample", "healthy_load",
                   "policy_timeline", "rl_policy", "rl_comparison"):
        assert (tmp_path / "figures" / f"{figure}.png").is_file(), figure
