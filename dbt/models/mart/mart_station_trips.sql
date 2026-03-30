with base as (
    select * from {{ ref('stg_bike_rentals') }}
)

select
    start_station_id,
    start_station_name,
    count(*)                            as total_departures,
    round(avg(duration_minutes), 2)     as avg_duration_minutes,
    count(distinct bike_id)             as unique_bikes
from base
group by 1, 2