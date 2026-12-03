-- Webshop accounts of every snapshot up to the one being built (history needs them all)
select
    {{ snapshot_from_filename() }} as snapshot_date,
    'webshop' as source_system,
    account_id,
    email,
    first_name,
    last_name,
    phone,
    postal_code,
    cast(created_at as timestamp) as created_at,
    cast(updated_at as timestamp) as updated_at
from {{ source('raw', 'webshop_accounts') }}
where {{ snapshot_from_filename() }} <= {{ snapshot_date() }}
