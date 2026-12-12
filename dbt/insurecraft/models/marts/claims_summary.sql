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

with payment_totals_by_claim as (
    select
        claim_id,
        sum(amount)   as total_paid,
        count(amount) as payment_count
    from {{ ref('stg_claim_payments') }}
    group by claim_id
)

select
    c.claim_id,
    'PH-' || left(encode(sha256(convert_to('{{ env_var("PSEUDONYM_SALT") }}' || c.policy_id, 'UTF8')), 'hex'), 12) as policy_ref,          
    ph.product,
    c.claim_type,
    c.peril,
    pc.region,
    pc.local_authority,
    pc.latitude,
    pc.longitude,
    c.loss_date,
    c.reported_date,
    c.reported_date::date - c.loss_date::date as days_to_report,
    c.status,
    (
        case
            when c.status in ('Settled', 'Declined', 'Closed') then c.closed_date::date
            else '{{ var("as_of_date") }}'::date
        end
    ) - c.reported_date::date as days_open,
    round(coalesce(pt.total_paid, 0)::numeric, 2) as total_paid,
    coalesce(pt.payment_count, 0)                 as payment_count
from {{ ref('stg_claims') }} c
inner join {{ ref('stg_policyholders') }} ph  on ph.policy_id = c.policy_id
left join {{ ref('stg_postcodes') }} pc       on pc.postcode = ph.postcode
left join payment_totals_by_claim pt          on pt.claim_id = c.claim_id
order by c.claim_id
