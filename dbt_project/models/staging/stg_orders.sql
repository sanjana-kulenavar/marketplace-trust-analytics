with source as (

    select * from {{ source('raw', 'orders') }}

),

renamed as (

    select
        order_id,
        listing_id,
        buyer_id,
        cast(ordered_at as timestamp)                    as ordered_at,
        cast(ordered_at as date)                         as ordered_date,
        cast(item_price_eur as decimal(10, 2))           as item_price_eur,
        cast(shipping_fee_eur as decimal(10, 2))         as shipping_fee_eur,
        cast(buyer_protection_fee_eur as decimal(10, 2)) as buyer_protection_fee_eur,
        cast(order_total_eur as decimal(10, 2))          as order_total_eur,
        lower(payment_status)                            as payment_status,
        lower(delivery_status)                           as delivery_status,
        cast(item_price_eur as decimal(10, 2))
            + cast(shipping_fee_eur as decimal(10, 2))
            + cast(buyer_protection_fee_eur as decimal(10, 2)) as calculated_total_eur
    from source

)

select * from renamed
