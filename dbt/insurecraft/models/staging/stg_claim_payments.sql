-- == First Design ==
-- Valid payments: same rules as clean_payments() in week 3. Negative amounts are recoveries and stay.
--
--      select distinct
--          payment_id,
--          claim_id,
--          amount::numeric(12, 2) as amount,
--          payment_date::date     as payment_date,
--          payment_type
--      from {{ source('insurecraft_raw', 'raw_claim_payments') }}
--      where amount is not null


-- Incremental Model
-- Valid payments: same rules as clean_payments() in week 3. Negative amounts are recoveries and stay.
-- Incremental: 
--      1. The first run builds the whole table
--      2. Later runs only add payments newer than the latest payment_date already loaded.
--      3. `unique_key` makes dbt replace a row rather than duplicate it.
-- === REFER TO 'Modules -> M4 - Orchestration -> Dbt -> dbt2 slides -> slide #63 (Incremental models process only new rows)' ===
{{ config(
    materialized='incremental',
    unique_key='payment_id',
    incremental_strategy='merge',
    on_schema_change='append_new_columns'
) }}

select distinct
    payment_id,
    claim_id,
    amount::numeric(12, 2) as amount,
    payment_date::date     as payment_date,
    payment_type
from {{ source('insurecraft_raw', 'raw_claim_payments') }}
where amount is not null
{% if is_incremental() %}
    -- only rows newer than what is already loaded
    and payment_date::date > (select max(payment_date) from {{ this }})
{% endif %}