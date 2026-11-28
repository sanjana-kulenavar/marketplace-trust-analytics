-- Moderation cannot happen before the report that triggered it.
select *
from {{ ref('int_listing_trust_signals') }}
where first_action_at is not null
  and first_report_at is not null
  and first_action_at < first_report_at
