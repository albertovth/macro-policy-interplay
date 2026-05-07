import os
import subprocess
import sys
from pathlib import Path


CORE_SCRIPTS = [
    "inflation.py",
    "interpolate_expected_inflation.py",
    "expected_inflation_monthly.py",
    "styringsrente.py",
    "real_interest_rate.py",
    "output_gap.py",
    "generate_gov_demand_gap.py",
    "generate_consumption_gap.py",
    "generate_investment_gap.py",
    "generate_net_export_gap.py",
    "merge_datasets.py",
]


def main():
    env = os.environ.copy()
    env.setdefault("MPLBACKEND", "Agg")

    for script in CORE_SCRIPTS:
        path = Path(script)
        if not path.exists():
            print(f"Missing pipeline script: {script}", file=sys.stderr)
            return 1

        print(f"\n=== Running {script} ===", flush=True)
        result = subprocess.run([sys.executable, script], env=env)
        if result.returncode != 0:
            print(f"Pipeline stopped: {script} failed with exit code {result.returncode}", file=sys.stderr)
            return result.returncode

    print("\nCore data pipeline complete.")
    print("Skipped save_final_model_data.py: core estimators use data/model_dataset.csv directly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
