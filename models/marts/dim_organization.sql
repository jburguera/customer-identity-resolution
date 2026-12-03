-- Company contacts of the billing system. Kept out of people on purpose.
select
    account_key as organization_key,
    account_id as contact_id,
    name_raw as legal_name,
    doc_norm as doc_id,
    email_norm as email,
    phone_norm as phone,
    postal_code,
    created_at
from {{ ref('int_accounts') }}
where is_organization
