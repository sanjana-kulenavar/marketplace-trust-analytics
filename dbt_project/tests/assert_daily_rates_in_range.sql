-- Rates are percentages and must stay between 0 and 100.
select *
from {{ ref('fct_trust_daily') }}
where removal_rate_pct < 0
   or removal_rate_pct > 100
   or action_rate_pct < 0
   or action_rate_pct > 100
   or reports_per_1000_listings < 0
