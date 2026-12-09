{#
  One row per policy: rebuild clean_policyholders() from week 3 in SQL.
  Macros that already exist (see macros/): {{ tidy('product') }} and {{ normalise_postcode('postcode') }}.
  Put the name of the column you want to clean inside the brackets.
  raw_policyholders has a _source_row column: use it to keep the FIRST row for each policy_id.
  Output columns: policy_id, product, postcode. Names and dates of birth must not leave this model.

  This hint is a Jinja comment on purpose: dbt would run the macros inside an ordinary -- comment.
#}

<<<<<<< HEAD
select 1 as todo  -- TODO: replace this line
=======
-- select 1 as todo  -- TODO: replace this line

-- Standardise the data as much as feasible
with standardised as (
    select
        _source_row::bigint              as source_row
        , upper({{ tidy('policy_id') }})   as policy_id
        , case lower({{ tidy('product') }})
            when 'buildings'              then 'Buildings'
            when 'contents'               then 'Contents'
            when 'buildings & contents'   then 'Buildings & Contents'
            when 'buildings and contents' then 'Buildings & Contents'
        end                              as product
        , {{ normalise_postcode('postcode') }} as postcode
    from {{ source('insurecraft_raw', 'raw_policyholders') }}
) -- Then select the columns we want
select distinct on (policy_id)
    policy_id
    , product
    , postcode
from standardised
where policy_id is not null
order by policy_id, _source_row
>>>>>>> 1020b3da954a9f7e07f9647a22ec72959e78d5c5
