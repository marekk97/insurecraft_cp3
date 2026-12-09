-- Valid payments: same rules as clean_payments() in week 3. Negative amounts are recoveries and stay.
select distinct
    payment_id,
    claim_id,
    amount::numeric(12, 2) as amount,
    payment_date::date     as payment_date,
    payment_type
from {{ source('insurecraft_raw', 'raw_claim_payments') }}
where amount is not null
