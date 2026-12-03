-- Store customers of every snapshot up to the one being built
select
    {{ snapshot_from_filename() }} as snapshot_date,
    'pos' as source_system,
    customer_id as account_id,
    full_name,
    phone,
    email,
    postal_code,
    doc_id,
    cast(created_at as timestamp) as created_at
from {{ source('raw', 'pos_customers') }}
where {{ snapshot_from_filename() }} <= {{ snapshot_date() }}
