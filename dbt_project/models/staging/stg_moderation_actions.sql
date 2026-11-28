with source as (

    select * from {{ source('raw', 'moderation_actions') }}

),

renamed as (

    select
        action_id,
        listing_id,
        moderator_id,
        cast(action_at as timestamp) as action_at,
        cast(action_at as date)      as action_date,
        lower(action_type)           as action_type,
        lower(policy)                as policy,
        notes_length,
        lower(action_type) <> 'no_action' as is_actioned
    from source

)

select * from renamed
