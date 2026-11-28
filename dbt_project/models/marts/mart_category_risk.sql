with as_of as (

    select max(metric_date) as as_of_date
    from {{ ref('fct_trust_daily') }}

),

base as (

    select
        f.*,
        a.as_of_date
    from {{ ref('fct_listing_trust') }} f
    cross join as_of a
    where f.created_date >= a.as_of_date - interval 89 day

),

aggregated as (

    select
        category,
        max(as_of_date)                                         as as_of_date,
        count(*)                                                as listings,
        count(*) filter (where report_count > 0)                as listings_reported,
        count(*) filter (where is_removed)                      as listings_removed,
        sum(report_count)                                       as reports_filed,
        sum(counterfeit_reports)                                as counterfeit_reports,
        sum(scam_reports)                                       as scam_reports,
        median(hours_to_first_action)                           as median_hours_to_action,
        count(*) filter (where risk_band = 'high')              as high_risk_listings
    from base
    group by category

)

select
    category,
    as_of_date,
    listings,
    listings_reported,
    listings_removed,
    reports_filed,
    counterfeit_reports,
    scam_reports,
    high_risk_listings,
    round(100.0 * listings_reported / nullif(listings, 0), 2)  as reported_rate_pct,
    round(100.0 * listings_removed / nullif(listings, 0), 2)   as removal_rate_pct,
    round(1000.0 * reports_filed / nullif(listings, 0), 2)     as reports_per_1000_listings,
    round(100.0 * counterfeit_reports / nullif(reports_filed, 0), 2) as counterfeit_share_pct,
    round(median_hours_to_action, 2)                           as median_hours_to_action,
    round(100.0 * high_risk_listings / nullif(listings, 0), 2) as high_risk_share_pct,
    rank() over (
        order by 100.0 * listings_removed / nullif(listings, 0) desc
    ) as removal_risk_rank
from aggregated
