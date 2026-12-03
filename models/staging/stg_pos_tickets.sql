-- Store tickets of the snapshot being built only. An empty customer_id is an anonymous sale.
select
    'pos' as source_system,
    ticket_id as sale_id,
    nullif(trim(customer_id), '') as account_id,
    store_code,
    cast(sold_at as timestamp) as sold_at,
    cast(total_eur as decimal(12, 2)) as total_eur,
    kind
from {{ source('raw', 'pos_tickets') }}
where {{ snapshot_from_filename() }} = {{ snapshot_date() }}
