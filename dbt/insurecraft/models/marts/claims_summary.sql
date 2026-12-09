{#
  One row per valid claim: the same table you built in Python in week 3, now in SQL.
  Build it from ref('stg_claims'), ref('stg_claim_payments'), ref('stg_policyholders') and ref('stg_postcodes').

  Columns, in this order:
    claim_id, policy_ref, product, claim_type, peril, region, local_authority, latitude, longitude,
    loss_date, reported_date, days_to_report, status, days_open, total_paid, payment_count

  Hints:
    policy_ref: 'PH-' || left(encode(sha256(convert_to('{{ env_var("PSEUDONYM_SALT") }}' || policy_id, 'UTF8')), 'hex'), 12)
    as-of date for open claims: '{{ var("as_of_date") }}'::date
    In Postgres, date minus date gives a whole number of days.
    Claims whose policy is missing from the export are excluded (as in week 3).

  This is a Jinja comment on purpose: dbt would run the {{ }} hints above inside an ordinary -- comment,
  and put your salt into the compiled SQL and the logs.
#}

select 


-- def build_claims_summary(claims: pd.DataFrame, payments: pd.DataFrame, policyholders: pd.DataFrame,
--                          postcodes: pd.DataFrame, as_of: str, salt: str) -> pd.DataFrame:
--     """One row per claim with SUMMARY_COLUMNS (see docs/brief.md for definitions).

--     - total_paid and payment_count come from the cleaned payments (0 when a claim has none).
--     - days_to_report = reported_date - loss_date.
--     - days_open = closed_date - reported_date for closed claims, otherwise as_of - reported_date.
--     - policy_ref replaces policy_id.
--     """
--     as_of_date = pd.Timestamp(as_of)

--     payment_totals = (
--         payments.groupby("claim_id")["amount"]
--         .agg(total_paid="sum", payment_count="count")
--         .reset_index()
--     )

--     df = (
--         claims
--         .merge(policyholders[["policy_id", "product", "postcode"]],
--                on="policy_id", how="inner", validate="many_to_one")
--         .merge(postcodes, on="postcode", how="left", validate="many_to_one")
--         .merge(payment_totals, on="claim_id", how="left", validate="one_to_one")
--     )

--     # Claims with no payments: 0, not NaN
--     df["total_paid"] = df["total_paid"].fillna(0).round(2)
--     df["payment_count"] = df["payment_count"].fillna(0).astype(int)

--     df["days_to_report"] = (df["reported_date"] - df["loss_date"]).dt.days

--     is_closed = df["status"].isin(["Settled", "Declined", "Closed"])
--     end_date = df["closed_date"].where(is_closed, as_of_date)
--     df["days_open"] = (end_date - df["reported_date"]).dt.days

--     # Replace policy_id with a pseudonymised reference
--     df["policy_ref"] = df["policy_id"].map(lambda policy_id: pseudonymise(policy_id, salt))

--     return df[SUMMARY_COLUMNS].sort_values("claim_id").reset_index(drop=True)




-- standardised as (
--     select
--         claim_id,
--         policy_id,
--         loss_date::date      as loss_date,
--         reported_date::date  as reported_date,
--         closed_date::date    as closed_date,
--         case lower({{ tidy('peril') }})
--             when 'escape of water'   then 'Escape of water'
--             when 'storm'             then 'Storm'
--             when 'flood'             then 'Flood'
--             when 'theft'             then 'Theft'
--             when 'fire'              then 'Fire'
--             when 'accidental damage' then 'Accidental damage'
--             when 'subsidence'        then 'Subsidence'
--         end as peril,
--         claim_type,
--         status,  -- TODO: map to Open / Settled / Declined / Closed / Reopened the same way ('clsd' means Closed)
--         description
--     from source
-- )
