with listings as (

    select * from {{ ref('stg_listings') }}

),

reports as (

    select
        listing_id,
        count(*)                                                as report_count,
        count(distinct reporter_id)                             as distinct_reporters,
        min(reported_at)                                        as first_report_at,
        max(reported_at)                                        as last_report_at,
        count(*) filter (where reason = 'counterfeit')          as counterfeit_reports,
        count(*) filter (where reason = 'scam')                 as scam_reports,
        count(*) filter (where reason = 'prohibited_item')      as prohibited_reports,
        count(*) filter (where reason = 'offensive_content')    as offensive_reports,
        count(*) filter (where reason = 'spam')                 as spam_reports,
        count(*) filter (where reason = 'wrong_category')       as wrong_category_reports,
        count(*) filter (where reason = 'other')                as other_reports,
        count(*) filter (where status = 'open')                 as open_reports,
        count(*) filter (where status = 'actioned')             as actioned_reports,
        count(*) filter (where status = 'dismissed')            as dismissed_reports,
        count(*) filter (where report_source = 'automated')     as automated_reports,
        count(*) filter (where report_source = 'member')        as member_reports,
        count(*) filter (where report_source = 'partner')       as partner_reports
    from {{ ref('stg_trust_reports') }}
    group by listing_id

),

actions as (

    select
        listing_id,
        count(*)                                                as moderation_touch_count,
        count(*) filter (where is_actioned)                     as moderation_action_count,
        min(action_at)                                          as first_touch_at,
        min(action_at) filter (where is_actioned)               as first_action_at,
        max(action_at)                                          as last_action_at,
        min(action_at) filter (where action_type = 'remove_listing') as first_removal_at,
        count(*) filter (where action_type = 'remove_listing')  as removal_count,
        count(*) filter (where action_type = 'warn_seller')     as warning_count,
        count(*) filter (where action_type = 'suspend_seller')  as suspension_count,
        count(*) filter (where action_type = 'escalate')        as escalation_count,
        count(*) filter (where action_type = 'no_action')       as dismissal_count
    from {{ ref('stg_moderation_actions') }}
    group by listing_id

),

joined as (

    select
        l.listing_id,
        l.seller_id,
        l.created_at,
        l.created_date,
        l.category,
        l.brand,
        l.price_eur,
        l.price_band,
        l.status,
        l.sold_at,
        coalesce(r.report_count, 0)              as report_count,
        coalesce(r.distinct_reporters, 0)        as distinct_reporters,
        r.first_report_at,
        r.last_report_at,
        coalesce(r.counterfeit_reports, 0)       as counterfeit_reports,
        coalesce(r.scam_reports, 0)              as scam_reports,
        coalesce(r.prohibited_reports, 0)        as prohibited_reports,
        coalesce(r.offensive_reports, 0)         as offensive_reports,
        coalesce(r.spam_reports, 0)              as spam_reports,
        coalesce(r.wrong_category_reports, 0)    as wrong_category_reports,
        coalesce(r.other_reports, 0)             as other_reports,
        coalesce(r.open_reports, 0)              as open_reports,
        coalesce(r.actioned_reports, 0)          as actioned_reports,
        coalesce(r.dismissed_reports, 0)         as dismissed_reports,
        coalesce(r.automated_reports, 0)         as automated_reports,
        coalesce(r.member_reports, 0)            as member_reports,
        coalesce(r.partner_reports, 0)           as partner_reports,
        coalesce(a.moderation_touch_count, 0)    as moderation_touch_count,
        coalesce(a.moderation_action_count, 0)   as moderation_action_count,
        a.first_touch_at,
        a.first_action_at,
        a.last_action_at,
        a.first_removal_at,
        coalesce(a.removal_count, 0)             as removal_count,
        coalesce(a.warning_count, 0)             as warning_count,
        coalesce(a.suspension_count, 0)          as suspension_count,
        coalesce(a.escalation_count, 0)          as escalation_count,
        coalesce(a.dismissal_count, 0)           as dismissal_count,
        coalesce(a.moderation_action_count, 0) > 0 as is_actioned,
        a.first_removal_at is not null           as is_removed_by_action,
        case
            when r.first_report_at is not null and a.first_action_at is not null
            then date_diff('minute', r.first_report_at, a.first_action_at) / 60.0
        end as hours_to_first_action
    from listings l
    left join reports r on l.listing_id = r.listing_id
    left join actions a on l.listing_id = a.listing_id

),

scored as (

    select
        *,
        least(
            100.0,
            counterfeit_reports * 40
            + scam_reports * 35
            + prohibited_reports * 25
            + offensive_reports * 10
            + report_count * 5
            + case when is_removed_by_action then 20 else 0 end
        ) as risk_score
    from joined

)

select
    *,
    case
        when risk_score >= 70 then 'high'
        when risk_score >= 40 then 'medium'
        when risk_score > 0   then 'low'
        else 'none'
    end as risk_band,
    open_reports > 0 and not is_actioned as needs_review,
    case
        when hours_to_first_action is null then false
        when hours_to_first_action <= 24 then true
        else false
    end as actioned_within_24h_of_report
from scored
