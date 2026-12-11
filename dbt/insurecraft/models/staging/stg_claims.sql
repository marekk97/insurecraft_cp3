-- Valid claims: rebuild clean_claims() from week 3 in SQL. The peril mapping is done for you.
with source as (
    select distinct * from {{ source('insurecraft_raw', 'raw_claims') }}   -- removes exact duplicate rows
),

standardised as (
    select
        claim_id,
        policy_id,
        loss_date::date      as loss_date,
        reported_date::date  as reported_date,
        closed_date::date    as closed_date,
        case lower({{ tidy('peril') }})
            when 'escape of water'   then 'Escape of water'
            when 'storm'             then 'Storm'
            when 'flood'             then 'Flood'
            when 'theft'             then 'Theft'
            when 'fire'              then 'Fire'
            when 'accidental damage' then 'Accidental damage'
            when 'subsidence'        then 'Subsidence'
        end as peril,
        claim_type,
        case lower({{ tidy('status') }})
            when 'open'     then 'Open'
            when 'settled'  then 'Settled'
            when 'declined' then 'Declined'
            when 'closed'   then 'Closed'
            when 'clsd'     then 'Closed'
            when 'reopened' then 'Reopened'
        end as status,
        description
    from source
),
-- Keep only valid claims (same rules as week 3),
valid as ( 
    select * from standardised
    where           peril is not null
        and        status is not null
        and     loss_date is not null
        and reported_date is not null
        and reported_date >= loss_date
)

--  then keep one row per claim_id
select distinct on (claim_id)
    claim_id
    , policy_id
    , loss_date
    , reported_date
    , closed_date
    , peril
    , claim_type
    , status
    , description
from valid
order by claim_id, reported_date, loss_date






















