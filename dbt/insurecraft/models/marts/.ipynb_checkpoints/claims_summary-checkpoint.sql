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

select 1 as todo  -- TODO: replace this line
