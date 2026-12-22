import subprocess
import sys
from pathlib import Path


PIPELINE_STEPS = [
    ("Generate sample billing data", "src/generate_sample_data.py"),
    ("Transform CSV to FOCUS Parquet", "src/transform_to_parquet.py"),
    ("Run DuckDB SQL cost analysis", "src/analyze_costs_duckdb.py"),
    ("Detect cost anomalies", "src/detect_anomalies.py"),
    ("Generate Markdown summary report", "src/generate_report.py"),
]


def run_step(label: str, script_path: str) -> None:
    path = Path(script_path)
    if not path.exists():
        print(f"[SKIP] {label} ({script_path} not found)")
        return

    print(f"\n==> Running: {label} ({script_path})")
    result = subprocess.run([sys.executable, script_path], check=False)
    if result.returncode != 0:
        print(f"[WARN] {script_path} exited with code {result.returncode}")
    else:
        print(f"[OK] Completed: {label}")


def main() -> None:
    print("Starting FinOpsFlow end-to-end pipeline...")
    for label, script_path in PIPELINE_STEPS:
        run_step(label, script_path)
    print("\nFinOpsFlow pipeline run finished.")


if __name__ == "__main__":
    main()