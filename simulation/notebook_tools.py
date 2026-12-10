"""Read saved experiments and display their figures in the chapter notebooks."""
import json
from pathlib import Path

from IPython.display import Image, Markdown, display

SIMULATION = Path(__file__).resolve().parent
OUTPUTS = SIMULATION / "outputs"

HARM_NAMES = {
    "ratio": "Ratio harm",
    "mass_phoretic": "Phoretic mass harm",
    "mass_action": "Mass-action harm",
}


def read_experiment(name):
    return json.loads((OUTPUTS / "cache" / f"{name}.json").read_text(encoding="utf-8"))


def read_checks():
    return json.loads((OUTPUTS / "checks.json").read_text(encoding="utf-8"))


def report_figure(name, width=800):
    """Embed the saved panel so it is visible when the notebook is opened."""
    display(Image(filename=str(OUTPUTS / "figures" / f"{name}.png"), width=width))


def show_table(columns, rows):
    def line(values):
        return "| " + " | ".join(str(value) for value in values) + " |"

    display(Markdown("\n".join([line(columns), line(["---"] * len(columns)), *map(line, rows)])))
