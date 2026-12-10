"""Reproduce the full sequence of figures, sweeps and numerical checks from the report."""
from pathlib import Path


def main():
    # These scripts share the outputs of earlier experiments in report order.
    # Each classroom notebook can also be run independently of this workflow.
    scripts = sorted((Path(__file__).resolve().parent / "experiments").glob("*.py"))
    namespace = {"__name__": "__main__"}
    for script in scripts:
        print(f"Running {script.stem}", flush=True)
        namespace["__file__"] = str(script)
        exec(compile(script.read_text(encoding="utf-8"), str(script), "exec"), namespace)


if __name__ == "__main__":
    main()
