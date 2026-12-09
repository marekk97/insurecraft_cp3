"""Run the same pipeline without Airflow: useful for testing, and a fallback if the sandbox misbehaves.

    python run_local.py          # reads .env, runs every task in DAG order, then dbt build
"""
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

here = Path(__file__).parent
sys.path.insert(0, str(here / "dags"))
load_dotenv(here / ".env")

from insurecraft_etl import elt_tasks  # noqa: E402


def main() -> None:
    for step in [elt_tasks.extract_load_claims, elt_tasks.extract_load_payments,
                 elt_tasks.extract_load_policyholders, elt_tasks.lookup_load_postcodes]:
        print(f"{step.__name__}: {step():,} rows")
    dbt_dir = here / os.environ.get("INSURECRAFT_DBT_DIR", "dbt/insurecraft")   # relative paths start at the repo root
    dbt_bin = os.environ.get("INSURECRAFT_DBT_BIN", "dbt")                      # full path to dbt if it is not on your PATH
    subprocess.run([dbt_bin, "build", "--profiles-dir", "."], cwd=dbt_dir, check=True)
    elt_tasks.reconcile()


# Airflow imports every .py file under /dags that mentions "airflow" and "dag", this one included.
# Without this guard it would run the whole pipeline each time Airflow re-reads the folder.
if __name__ == "__main__":
    main()
