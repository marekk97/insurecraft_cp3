"""The Python callables behind each Airflow task. Plain functions, so they can be tested and run
without Airflow (see run_local.py). Extract and load only: dbt does the transforming.

Configuration comes from the `.env` file in the repo root (copy .env.example), read by file path so it
works the same from Airflow, from run_local.py and from a terminal:
    INSURECRAFT_DB_HOST, INSURECRAFT_DB_PORT, INSURECRAFT_DB_USER, INSURECRAFT_DB_PASSWORD, INSURECRAFT_DB_NAME
    INSURECRAFT_DB_ROLE      the shared role every table is created as (default insurecraft_learner)
    TARGET_SCHEMA            your group's schema for this slot, e.g. w5_g1
    POLICYHOLDERS_CSV        path to policyholders.csv (relative paths start at the repo root)
    POSTCODES_OFFLINE_FILE   optional snapshot if postcodes.io is unavailable
    RECONCILE_SCHEMA         optional: a schema holding the week 3 Python claims_summary to compare against
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from insurecraft_etl.extract import (extract_claim_payments, extract_claims, extract_policyholders,
                                     lookup_postcodes)
from insurecraft_etl.load import load_table
from insurecraft_etl.transform import normalise_postcode

REPO_ROOT = Path(__file__).resolve().parents[2]   # the folder that holds .env, dags/ and dbt/
load_dotenv(REPO_ROOT / ".env")                   # values already set in the environment win

REQUIRED = ["INSURECRAFT_DB_HOST", "INSURECRAFT_DB_USER", "INSURECRAFT_DB_PASSWORD", "INSURECRAFT_DB_NAME",
            "TARGET_SCHEMA", "PSEUDONYM_SALT"]
OLD_PLACEHOLDERS = {"DB_HOST", "YOUR_LOGIN", "YOUR_PASSWORD", "ask-your-trainer"}


def check_config(extra: list[str] | None = None) -> None:
    """Stop with a short message if .env is missing values or still has the placeholders."""
    bad = []
    for key in REQUIRED + (extra or []):
        value = os.environ.get(key, "").strip()
        if not value or value.startswith("<") or value in OLD_PLACEHOLDERS:
            bad.append(key)
    if bad:
        raise RuntimeError(f"Fill in these values in {REPO_ROOT / '.env'}: {', '.join(bad)}")


def _repo_path(value: str) -> str:
    """Relative paths start at the repo root, whatever folder the code is run from."""
    p = Path(value)
    return str(p if p.is_absolute() else REPO_ROOT / p)


def _engine():
    check_config()
    e = os.environ
    url = (f"postgresql+psycopg://{e['INSURECRAFT_DB_USER']}:{e['INSURECRAFT_DB_PASSWORD']}"
           f"@{e['INSURECRAFT_DB_HOST']}:{e.get('INSURECRAFT_DB_PORT', '5432')}/{e['INSURECRAFT_DB_NAME']}")
    # Create every table as the shared role, so any teammate can replace it on a rerun.
    role = e.get("INSURECRAFT_DB_ROLE", "insurecraft_learner")
    return create_engine(url, connect_args={"options": f"-c role={role}"} if role else {})


def _schema() -> str:
    return os.environ["TARGET_SCHEMA"]


def extract_load_claims() -> int:
    """claims_ops.claims -> raw_claims, untouched."""
    engine = _engine()
    return load_table(extract_claims(engine), "raw_claims", engine, schema=_schema())


def extract_load_payments() -> int:
    """claims_ops.claim_payments -> raw_claim_payments, untouched."""
    engine = _engine()
    return load_table(extract_claim_payments(engine), "raw_claim_payments", engine, schema=_schema())


def extract_load_policyholders() -> int:
    """policyholders.csv -> raw_policyholders, all text, with _source_row so dbt can keep the first duplicate."""
    check_config(["POLICYHOLDERS_CSV"])
    df = extract_policyholders(_repo_path(os.environ["POLICYHOLDERS_CSV"]))
    df.insert(0, "_source_row", range(len(df)))
    return load_table(df, "raw_policyholders", _engine(), schema=_schema())


def lookup_load_postcodes() -> int:
    """Look up every valid policyholder postcode on postcodes.io -> raw_postcodes.

    The API only accepts real postcodes, so this is the one place the EL step normalises anything.
    """
    engine = _engine()
    with engine.connect() as conn:
        raw = conn.execute(text(f"SELECT DISTINCT postcode FROM {_schema()}.raw_policyholders")).scalars().all()
    valid = sorted({p for p in (normalise_postcode(x) for x in raw) if p})
    offline = os.environ.get("POSTCODES_OFFLINE_FILE")
    lookup = lookup_postcodes(valid, offline_file=_repo_path(offline) if offline else None)
    return load_table(lookup, "raw_postcodes", engine, schema=_schema())


RECONCILE_SQL = """
WITH dbt AS (SELECT claim_id, policy_ref, peril, status, days_to_report, days_open,
                    round(total_paid::numeric, 2) AS total_paid, payment_count FROM {new}.claims_summary),
     py  AS (SELECT claim_id, policy_ref, peril, status, days_to_report, days_open,
                    round(total_paid::numeric, 2) AS total_paid, payment_count FROM {old}.claims_summary)
SELECT
    (SELECT count(*) FROM dbt) AS dbt_rows,
    (SELECT count(*) FROM py)  AS python_rows,
    (SELECT sum(total_paid) FROM dbt) AS dbt_total_paid,
    (SELECT sum(total_paid) FROM py)  AS python_total_paid,
    (SELECT count(*) FROM (SELECT * FROM dbt EXCEPT SELECT * FROM py) a) AS only_in_dbt,
    (SELECT count(*) FROM (SELECT * FROM py EXCEPT SELECT * FROM dbt) b) AS only_in_python
"""


def reconcile() -> dict:
    """Same data, same rules, different architecture: the dbt output must match week 3's Python output."""
    old = os.environ.get("RECONCILE_SCHEMA")
    if not old:
        print("RECONCILE_SCHEMA not set: skipping reconciliation")
        return {}
    with _engine().connect() as conn:
        row = conn.execute(text(RECONCILE_SQL.format(new=_schema(), old=old))).mappings().one()
    result = {k: (float(v) if v is not None and k.endswith("paid") else v) for k, v in row.items()}
    print(result)
    if result["only_in_dbt"] or result["only_in_python"] or result["dbt_rows"] != result["python_rows"]:
        raise ValueError(f"dbt and Python outputs differ: {result}")
    return result
