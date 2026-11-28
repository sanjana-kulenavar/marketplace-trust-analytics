-- A listing is removed if and only if a remove_listing action exists, and a
-- removed listing must not also be modelled as sold.
select *
from {{ ref('fct_listing_trust') }}
where is_removed <> (removal_count > 0)
   or (is_removed and is_sold)
