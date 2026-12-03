select *
from {{ ref('mart_f4_accuracy') }}
where share_within_tolerance < 0 or share_within_tolerance > 1
