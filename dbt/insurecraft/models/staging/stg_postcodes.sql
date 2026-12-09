-- One row per postcode. postcodes.io only gives England a region, so fall back to the country.
select distinct on (postcode)
    postcode,
    coalesce(region, country)       as region,
    admin_district                  as local_authority,
    latitude::double precision      as latitude,
    longitude::double precision     as longitude
from {{ source('insurecraft_raw', 'raw_postcodes') }}
order by postcode
