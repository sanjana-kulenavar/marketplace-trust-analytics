-- Counts and durations must never be negative.
select *
from {{ ref('fct_listing_trust') }}
where report_count < 0
   or counterfeit_reports < 0
   or scam_reports < 0
   or prohibited_reports < 0
   or offensive_reports < 0
   or spam_reports < 0
   or wrong_category_reports < 0
   or other_reports < 0
   or moderation_action_count < 0
   or removal_count < 0
   or risk_score < 0
   or risk_score > 100
   or hours_to_first_action < 0
