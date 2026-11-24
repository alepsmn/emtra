{% set snapshots = ref('stg_snapshots') %}
{% set arrivals = ref('stg_arrivals') %}
{% if execute %}
{% set bands = f4_config('bands') %}
{% set f4 = f4_config('f4') %}
with estimates as (
    select s.*,
           max(polled_at) over () as observed_until,
           timezone('{{ bands.timezone }}', polled_at) as local_poll,
           polled_at + time_left_s * interval '1 second' as predicted_at
    from {{ snapshots }} s
), windows as (
    select *,
           predicted_at + interval '{{ f4.pairing_grace_s }} seconds' as window_end,
           cast(local_poll as date) as service_day,
           case
               {% for name, hours in bands.groups.items() %}
               when hour(local_poll) >= {{ hours[0] }} and hour(local_poll) < {{ hours[1] }}
                   then '{{ name }}'
               {% endfor %}
           end as band_group,
           case
               {% for lo, hi, name in bands.horizon_bands %}
               when time_left_s >= {{ lo }} and time_left_s {{ '<=' if loop.last else '<' }} {{ hi }}
                   then '{{ name }}'
               {% endfor %}
           end as horizon_band
    from estimates
), paired as (
    select w.*,
           case when horizon_band is null then 'excluded'
                when window_end > observed_until then 'censored'
                when a.arrival_time <= window_end then 'fulfilled'
                else 'never_fulfilled' end as outcome,
           a.arrival_time
    from windows w
    asof left join {{ arrivals }} a
        on w.stop_id = a.stop_id and w.line_id = a.line_id and w.bus_id = a.bus_id
       and w.polled_at <= a.arrival_time
), errors as (
    select *, case when outcome = 'fulfilled'
                   then epoch(arrival_time - predicted_at) end as error_s
    from paired
)
select msg_id, estimate_pos, polled_at, stop_id, line_id, bus_id, time_left_s,
       service_day, band_group, horizon_band, outcome, error_s,
       case horizon_band
           {% for name, limits in f4.tolerance_s.items() %}
           when '{{ name }}' then error_s between -{{ limits[0] }} and {{ limits[1] }}
           {% endfor %}
       end as within_tolerance
from errors
{% endif %}
