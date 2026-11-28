with as_of as (

    select max(metric_date) as as_of_date
    from {{ ref('fct_trust_daily') }}

),

current_window as (

    select
        count(*)                                  as days_observed,
        sum(d.listings_created)                   as listings_created,
        sum(d.listings_removed_cohort)            as listings_removed_cohort,
        sum(d.listings_removed_by_action)         as listings_removed_by_action,
        sum(d.reports_filed)                      as reports_filed,
        sum(d.reports_actioned)                   as reports_actioned,
        sum(d.reports_open)                       as reports_open,
        sum(d.counterfeit_reports)                as counterfeit_reports,
        sum(d.scam_reports)                       as scam_reports,
        sum(d.high_risk_listings_created)         as high_risk_listings
    from {{ ref('fct_trust_daily') }} d
    cross join as_of a
    where d.metric_date > a.as_of_date - interval 30 day

),

previous_window as (

    select
        sum(d.listings_created)                   as listings_created,
        sum(d.listings_removed_cohort)            as listings_removed_cohort,
        sum(d.reports_filed)                      as reports_filed,
        sum(d.reports_actioned)                   as reports_actioned,
        sum(d.counterfeit_reports)                as counterfeit_reports,
        sum(d.high_risk_listings_created)         as high_risk_listings
    from {{ ref('fct_trust_daily') }} d
    cross join as_of a
    where d.metric_date <= a.as_of_date - interval 30 day
      and d.metric_date >  a.as_of_date - interval 60 day

),

current_sla as (

    select
        median(hours_to_first_action)                 as median_hours,
        quantile_cont(hours_to_first_action, 0.9)     as p90_hours
    from {{ ref('fct_listing_trust') }} f
    cross join as_of a
    where f.created_date > a.as_of_date - interval 30 day
      and f.hours_to_first_action is not null

),

previous_sla as (

    select
        median(hours_to_first_action)                 as median_hours,
        quantile_cont(hours_to_first_action, 0.9)     as p90_hours
    from {{ ref('fct_listing_trust') }} f
    cross join as_of a
    where f.created_date <= a.as_of_date - interval 30 day
      and f.created_date >  a.as_of_date - interval 60 day
      and f.hours_to_first_action is not null

),

top_category as (

    select category
    from {{ ref('mart_category_risk') }}
    order by removal_risk_rank, category
    limit 1

)

select
    a.as_of_date,
    current_timestamp                                              as generated_at,
    c.days_observed,
    c.listings_created,
    c.reports_filed,
    round(1000.0 * c.reports_filed / nullif(c.listings_created, 0), 2)
        as reports_per_1000_listings,
    round(100.0 * c.reports_actioned / nullif(c.reports_filed, 0), 2)
        as action_rate_pct,
    c.listings_removed_cohort,
    round(100.0 * c.listings_removed_cohort / nullif(c.listings_created, 0), 2)
        as removal_rate_pct,
    c.listings_removed_by_action,
    c.counterfeit_reports,
    round(100.0 * c.counterfeit_reports / nullif(c.reports_filed, 0), 2)
        as counterfeit_share_pct,
    c.scam_reports,
    c.reports_open,
    c.high_risk_listings,
    round(100.0 * c.high_risk_listings / nullif(c.listings_created, 0), 2)
        as high_risk_share_pct,
    round(cs.median_hours, 2)                                      as median_hours_to_action,
    round(cs.p90_hours, 2)                                         as p90_hours_to_action,
    (select category from top_category)                            as top_removal_risk_category,

    -- Previous 30-day comparison window, used for dashboard deltas.
    p.listings_created                                             as listings_created_prev_30d,
    p.reports_filed                                                as reports_filed_prev_30d,
    round(1000.0 * p.reports_filed / nullif(p.listings_created, 0), 2)
        as reports_per_1000_listings_prev_30d,
    round(100.0 * p.reports_actioned / nullif(p.reports_filed, 0), 2)
        as action_rate_pct_prev_30d,
    round(100.0 * p.listings_removed_cohort / nullif(p.listings_created, 0), 2)
        as removal_rate_pct_prev_30d,
    round(100.0 * p.counterfeit_reports / nullif(p.reports_filed, 0), 2)
        as counterfeit_share_pct_prev_30d,
    round(100.0 * p.high_risk_listings / nullif(p.listings_created, 0), 2)
        as high_risk_share_pct_prev_30d,
    round(ps.median_hours, 2)                                      as median_hours_to_action_prev_30d
from as_of a
cross join current_window c
cross join previous_window p
cross join current_sla cs
cross join previous_sla ps
