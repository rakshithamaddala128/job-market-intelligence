"""Run the full data pipeline, in order, from raw data to dashboard files.

Usage:
    python run_pipeline.py

Needs the raw datasets in data/raw/ (see README). Stops at the first step
that fails.
"""

import subprocess
import sys
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent

STEPS = [
    "src/clean_data.py",
    "src/create_skill_taxonomy.py",
    "src/classify_india_roles.py",
    "src/classify_job_roles.py",
    "src/extract_india_skills.py",
    "src/extract_skills.py",
    "src/compare_markets.py",
    "src/analyze_global_skills.py",
    "src/analyze_pay_by_skill.py",
    "src/build_learning_paths.py",
]


def main():
    for number, script in enumerate(STEPS, start=1):
        print(f"\n[{number}/{len(STEPS)}] {script}", flush=True)
        started = time.time()

        # Some scripts use paths relative to the project root.
        result = subprocess.run(
            [sys.executable, script],
            cwd=PROJECT_DIR,
            stdout=subprocess.DEVNULL,
            check=False,
        )

        if result.returncode != 0:
            print(f"FAILED: {script} (exit code {result.returncode})")
            sys.exit(result.returncode)

        print(f"    done in {time.time() - started:.0f}s", flush=True)

    print("\nPipeline completed.")


if __name__ == "__main__":
    main()
