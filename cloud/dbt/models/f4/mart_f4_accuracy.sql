select service_day, line_id, band_group, horizon_band,
       count(*) filter (where outcome <> 'censored') as n,
       count(*) filter (where outcome = 'censored') as n_censored,
       avg(abs(error_s)) as mae_s,
       median(error_s) as median_signed_error_s,
       avg(within_tolerance::integer) as share_within_tolerance,
       avg((outcome = 'never_fulfilled')::integer)
           filter (where outcome <> 'censored') as share_never_fulfilled
from {{ ref('int_estimate_outcomes') }}
where outcome <> 'excluded'
group by service_day, line_id, band_group, horizon_band
