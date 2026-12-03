-- Billing contacts (people and companies) of every snapshot up to the one being built
select
    {{ snapshot_from_filename() }} as snapshot_date,
    'erp' as source_system,
    contact_id as account_id,
    contact_type,
    legal_name,
    doc_id,
    email,
    phone,
    postal_code,
    cast(created_at as timestamp) as created_at
from {{ source('raw', 'erp_contacts') }}
where {{ snapshot_from_filename() }} <= {{ snapshot_date() }}
