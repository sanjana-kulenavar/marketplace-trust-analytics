with source as (

    select * from {{ source('raw', 'trust_reports') }}

),

renamed as (

    select
        report_id,
        listing_id,
        reporter_id,
        cast(reported_at as timestamp) as reported_at,
        cast(reported_at as date)      as reported_date,
        lower(reason)                  as reason,
        lower(report_source)           as report_source,
        lower(status)                  as status,
        details_length,
        status = 'open'                as is_open,
        status = 'actioned'            as is_actioned,
        status = 'dismissed'           as is_dismissed
    from source

)

select * from renamed
