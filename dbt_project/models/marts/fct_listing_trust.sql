with signals as (

    select * from {{ ref('int_listing_trust_signals') }}

),

listings as (

    select * from {{ ref('dim_listings') }}

)

select
    l.listing_id,
    l.seller_id,
    l.created_date,
    l.category,
    l.brand,
    l.price_band,
    l.status,
    l.is_sold,
    l.is_removed,
    l.is_authenticity_checked,
    s.report_count,
    s.distinct_reporters,
    s.counterfeit_reports,
    s.scam_reports,
    s.prohibited_reports,
    s.offensive_reports,
    s.spam_reports,
    s.wrong_category_reports,
    s.other_reports,
    s.open_reports,
    s.actioned_reports,
    s.dismissed_reports,
    s.automated_reports,
    s.member_reports,
    s.partner_reports,
    s.moderation_touch_count,
    s.moderation_action_count,
    s.removal_count,
    s.warning_count,
    s.suspension_count,
    s.escalation_count,
    s.is_actioned,
    s.actioned_within_24h_of_report,
    s.first_report_at,
    s.first_action_at,
    s.first_removal_at,
    s.hours_to_first_action,
    s.risk_score,
    s.risk_band,
    s.needs_review
from signals s
inner join listings l on s.listing_id = l.listing_id
