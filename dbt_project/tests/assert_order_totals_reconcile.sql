-- The order total must equal item + shipping + buyer protection fee.
select *
from {{ ref('stg_orders') }}
where abs(order_total_eur - calculated_total_eur) > 0.01
