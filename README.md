# InsureCraft ELT — week 5 starter (cp3)
Airflow extracts and loads; dbt transforms. Read `docs/brief.md`.
- `dags/insurecraft_elt.py` — finish the TODOs. The DAG ID gets your username automatically. Task code is ready in `dags/insurecraft_etl/elt_tasks.py`.
- `dbt/insurecraft/` — sources, macros, `stg_claim_payments` and `stg_postcodes` are done; finish `stg_claims`, `stg_policyholders`, `claims_summary` and the tests.
- `python run_local.py` runs the pipeline without Airflow for debugging (needs `.env`).
