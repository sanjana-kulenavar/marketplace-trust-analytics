with source as (

    select * from {{ source('raw', 'listings') }}

),

renamed as (

    select
        listing_id,
        seller_id,
        cast(created_at as timestamp)      as created_at,
        cast(created_at as date)           as created_date,
        date_trunc('month', created_at)    as created_month,
        lower(category)                    as category,
        coalesce(nullif(trim(brand), ''), 'unknown') as brand,
        lower(condition)                   as condition,
        cast(price_eur as decimal(10, 2))  as price_eur,
        lower(status)                      as status,
        cast(sold_at as timestamp)         as sold_at,
        cast(sold_at as date)              as sold_date,
        photo_count,
        description_length,
        coalesce(is_authenticity_checked, false) as is_authenticity_checked,
        case
            when price_eur < 10  then 'under_10'
            when price_eur < 25  then '10_to_24'
            when price_eur < 50  then '25_to_49'
            when price_eur < 100 then '50_to_99'
            when price_eur < 250 then '100_to_249'
            else '250_plus'
        end as price_band
    from source

)

select * from renamed
