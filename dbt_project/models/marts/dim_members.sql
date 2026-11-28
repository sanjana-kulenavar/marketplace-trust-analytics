with members as (

    select * from {{ ref('stg_members') }}

),

listing_rollup as (

    select
        l.seller_id                                      as member_id,
        count(*)                                         as lifetime_listings,
        count(*) filter (where l.status = 'sold')        as lifetime_sold_listings,
        count(*) filter (where t.report_count > 0)       as listings_reported,
        count(*) filter (where t.is_removed_by_action)   as listings_removed,
        min(l.created_at)                                as first_listing_at,
        max(l.created_at)                                as last_listing_at
    from {{ ref('stg_listings') }} l
    left join {{ ref('int_listing_trust_signals') }} t
        on l.listing_id = t.listing_id
    group by l.seller_id

),

enriched as (

    select
        m.member_id,
        m.country,
        m.age_bucket,
        m.account_status,
        m.acquisition_channel,
        m.is_verified,
        m.signup_date,
        date_diff('day', m.signup_date, current_date) as account_age_days,
        coalesce(r.lifetime_listings, 0)      as lifetime_listings,
        coalesce(r.lifetime_sold_listings, 0) as lifetime_sold_listings,
        coalesce(r.listings_reported, 0)      as listings_reported,
        coalesce(r.listings_removed, 0)       as listings_removed,
        r.first_listing_at,
        r.last_listing_at,
        round(
            100.0 * coalesce(r.listings_removed, 0)
            / nullif(r.lifetime_listings, 0), 2
        ) as removal_rate_pct,
        round(
            100.0 * coalesce(r.listings_reported, 0)
            / nullif(r.lifetime_listings, 0), 2
        ) as report_rate_pct
    from members m
    left join listing_rollup r on m.member_id = r.member_id

),

scored as (

    select
        *,
        case
            when listings_removed >= 3 then 'high'
            when coalesce(removal_rate_pct, 0) >= 15 then 'high'
            when listings_removed >= 1 then 'medium'
            when coalesce(report_rate_pct, 0) >= 10 then 'medium'
            else 'low'
        end as risk_tier
    from enriched

)

select
    *,
    risk_tier = 'high' as is_high_risk_seller
from scored
