with base as (
    select * from {{ ref('stg_bike_rentals') }}
)

select
    start_day,
    year,
    month,
    day_name,
    day_of_week,
    count(*)                            as total_trips,
    round(avg(duration_minutes), 2)     as avg_duration_minutes,
    count(distinct bike_id)             as unique_bikes_used,
    count(distinct start_station_id)    as unique_stations_used
from base
group by 1, 2, 3, 4, 5