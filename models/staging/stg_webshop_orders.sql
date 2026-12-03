-- Webshop orders of the snapshot being built only: each extract holds every sale to date
select
    'webshop' as source_system,
    order_id as sale_id,
    nullif(trim(account_id), '') as account_id,
    cast(ordered_at as timestamp) as sold_at,
    cast(total_eur as decimal(12, 2)) as total_eur,
    status
from {{ source('raw', 'webshop_orders') }}
where {{ snapshot_from_filename() }} = {{ snapshot_date() }}
