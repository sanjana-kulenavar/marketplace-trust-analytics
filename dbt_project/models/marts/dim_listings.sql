with listings as (

    select * from {{ ref('stg_listings') }}

),

members as (

    select * from {{ ref('dim_members') }}

)

select
    l.listing_id,
    l.seller_id,
    m.country                                        as seller_country,
    m.risk_tier                                      as seller_risk_tier,
    l.category,
    l.brand,
    l.condition,
    l.price_eur,
    l.price_band,
    l.created_at,
    l.created_date,
    l.created_month,
    l.status,
    l.sold_at,
    l.sold_date,
    date_diff('day', m.signup_date, l.created_date) as seller_account_age_days_at_listing,
    l.photo_count,
    l.description_length,
    l.is_authenticity_checked,
    l.status = 'sold'    as is_sold,
    l.status = 'removed' as is_removed
from listings l
left join members m on l.seller_id = m.member_id
