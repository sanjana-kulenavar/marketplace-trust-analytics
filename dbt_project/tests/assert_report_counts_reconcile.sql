-- The reason buckets must add up to the total report count.
select *
from {{ ref('fct_listing_trust') }}
where report_count <> (
    counterfeit_reports
    + scam_reports
    + prohibited_reports
    + offensive_reports
    + spam_reports
    + wrong_category_reports
    + other_reports
)
