with bounds as (

    select min(created_date) as min_date, max(created_date) as max_date
    from {{ ref('stg_listings') }}
    union all
    select min(reported_date), max(reported_date)
    from {{ ref('stg_trust_reports') }}
    union all
    select min(action_date), max(action_date)
    from {{ ref('stg_moderation_actions') }}

),

date_bounds as (

    select min(min_date) as min_date, max(max_date) as max_date
    from bounds

),

days as (

    select cast(min_date + i * interval 1 day as date) as metric_date
    from date_bounds,
         generate_series(0, date_diff('day', min_date, max_date)) as t(i)

),

listing_activity as (

    select
        l.created_date                                    as metric_date,
        count(*)                                          as listings_created,
        count(*) filter (where l.status = 'removed')      as listings_removed_cohort,
        count(*) filter (where t.risk_band = 'high')      as high_risk_listings_created
    from {{ ref('stg_listings') }} l
    left join {{ ref('int_listing_trust_signals') }} t
        on l.listing_id = t.listing_id
    group by l.created_date

),

report_activity as (

    select
        reported_date                                             as metric_date,
        count(*)                                                  as reports_filed,
        count(*) filter (where status = 'actioned')               as reports_actioned,
        count(*) filter (where status = 'dismissed')              as reports_dismissed,
        count(*) filter (where status = 'open')                   as reports_open,
        count(*) filter (where reason = 'counterfeit')            as counterfeit_reports,
        count(*) filter (where reason = 'scam')                   as scam_reports,
        count(*) filter (where reason = 'prohibited_item')        as prohibited_reports,
        count(*) filter (where report_source = 'automated')       as automated_reports
    from {{ ref('stg_trust_reports') }}
    group by reported_date

),

removal_workload as (

    select
        cast(first_removal_at as date) as metric_date,
        count(*)                       as listings_removed_by_action
    from {{ ref('int_listing_trust_signals') }}
    where first_removal_at is not null
    group by cast(first_removal_at as date)

),

action_sla as (

    select
        cast(first_action_at as date)                 as metric_date,
        avg(hours_to_first_action)                    as avg_hours_to_action,
        median(hours_to_first_action)                 as median_hours_to_action
    from {{ ref('int_listing_trust_signals') }}
    where first_action_at is not null
      and hours_to_first_action is not null
    group by cast(first_action_at as date)

),

daily as (

    select
        d.metric_date,
        coalesce(la.listings_created, 0)            as listings_created,
        coalesce(la.listings_removed_cohort, 0)     as listings_removed_cohort,
        coalesce(la.high_risk_listings_created, 0)  as high_risk_listings_created,
        coalesce(ra.reports_filed, 0)               as reports_filed,
        coalesce(ra.reports_actioned, 0)            as reports_actioned,
        coalesce(ra.reports_dismissed, 0)           as reports_dismissed,
        coalesce(ra.reports_open, 0)                as reports_open,
        coalesce(ra.counterfeit_reports, 0)         as counterfeit_reports,
        coalesce(ra.scam_reports, 0)                as scam_reports,
        coalesce(ra.prohibited_reports, 0)          as prohibited_reports,
        coalesce(ra.automated_reports, 0)           as automated_reports,
        coalesce(rw.listings_removed_by_action, 0)  as listings_removed_by_action,
        sla.avg_hours_to_action,
        sla.median_hours_to_action
    from days d
    left join listing_activity la on d.metric_date = la.metric_date
    left join report_activity ra on d.metric_date = ra.metric_date
    left join removal_workload rw on d.metric_date = rw.metric_date
    left join action_sla sla on d.metric_date = sla.metric_date

)

select
    metric_date,
    listings_created,
    listings_removed_cohort,
    listings_removed_by_action,
    high_risk_listings_created,
    reports_filed,
    reports_actioned,
    reports_dismissed,
    reports_open,
    counterfeit_reports,
    scam_reports,
    prohibited_reports,
    automated_reports,
    round(
        100.0 * listings_removed_cohort / nullif(listings_created, 0), 2
    ) as removal_rate_pct,
    round(
        1000.0 * reports_filed / nullif(listings_created, 0), 2
    ) as reports_per_1000_listings,
    round(
        100.0 * reports_actioned / nullif(reports_filed, 0), 2
    ) as action_rate_pct,
    round(avg_hours_to_action, 2)    as avg_hours_to_action,
    round(median_hours_to_action, 2) as median_hours_to_action,

    -- 28-day rolling versions reduce day-of-week noise for the dashboard.
    sum(listings_created) over (
        order by metric_date rows between 27 preceding and current row
    ) as listings_created_28d,
    sum(reports_filed) over (
        order by metric_date rows between 27 preceding and current row
    ) as reports_filed_28d,
    sum(listings_removed_cohort) over (
        order by metric_date rows between 27 preceding and current row
    ) as listings_removed_28d,
    round(
        1000.0 * sum(reports_filed) over (
            order by metric_date rows between 27 preceding and current row
        ) / nullif(sum(listings_created) over (
            order by metric_date rows between 27 preceding and current row
        ), 0), 2
    ) as reports_per_1000_listings_28d,
    round(
        100.0 * sum(listings_removed_cohort) over (
            order by metric_date rows between 27 preceding and current row
        ) / nullif(sum(listings_created) over (
            order by metric_date rows between 27 preceding and current row
        ), 0), 2
    ) as removal_rate_pct_28d,
    round(
        100.0 * sum(reports_actioned) over (
            order by metric_date rows between 27 preceding and current row
        ) / nullif(sum(reports_filed) over (
            order by metric_date rows between 27 preceding and current row
        ), 0), 2
    ) as action_rate_pct_28d
from daily
