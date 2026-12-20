"""Run the full Movie Ratings and Box-Office Analysis pipeline end to end.

Usage from the project root:
    python src/run_pipeline.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STEPS = [
    ("Clean raw movie data", ROOT / "src" / "01_Clean_Data.py"),
    ("Load SQLite star schema & run SQL queries", ROOT / "src" / "02_load_sql.py"),
    ("Generate KPIs and static charts", ROOT / "src" / "04_analysis_charts.py"),
    ("Run pipeline validation tests", ROOT / "Tests" / "test_pipeline.py"),
]


def main() -> None:
    for index, (label, script) in enumerate(STEPS, start=1):
        print(f"\n=== Step {index}/{len(STEPS)}: {label} ({script.relative_to(ROOT)}) ===")
        result = subprocess.run([sys.executable, "-u", str(script)], cwd=ROOT)
        if result.returncode != 0:
            print(f"\nPipeline stopped: '{label}' failed with exit code {result.returncode}.")
            sys.exit(result.returncode)

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
