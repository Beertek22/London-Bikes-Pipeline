with source as (
    select * from {{ source('bikes_raw', 'bike_rentals') }}
),

cleaned as (
    select
        cast(rental_id as int64)                          as rental_id,
        cast(bike_id as int64)                            as bike_id,
        bike_model,
        cast(start_date as datetime)                      as start_date,
        cast(startstation_id as int64)                    as start_station_id,
        startstation_name                                 as start_station_name,
        cast(end_date as datetime)                        as end_date,
        cast(endstation_id as int64)                      as end_station_id,
        endstation_name                                   as end_station_name,
        cast(duration_ms as float64)                      as duration_ms,
        round(cast(duration_ms as float64) / 60000, 2)   as duration_minutes,
        date(cast(start_date as datetime))                as start_day,
        extract(hour from cast(start_date as datetime))   as start_hour,
        extract(dayofweek from cast(start_date as datetime)) as day_of_week,
        format_date('%A', date(cast(start_date as datetime))) as day_name,
        extract(month from cast(start_date as datetime))  as month,
        extract(year from cast(start_date as datetime))   as year
    from source
    where rental_id is not null
      and start_date is not null
)

select * from cleaned