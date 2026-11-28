with source as (

    select * from {{ source('raw', 'members') }}

),

renamed as (

    select
        member_id,
        cast(signup_at as timestamp)      as signup_at,
        cast(signup_at as date)           as signup_date,
        lower(country)                    as country,
        age_bucket,
        lower(account_status)             as account_status,
        lower(acquisition_channel)        as acquisition_channel,
        coalesce(is_verified, false)      as is_verified,
        date_diff('day', cast(signup_at as date), current_date) as account_age_days
        -- email and phone are intentionally not selected: raw-only PII.
    from source

)

select * from renamed
