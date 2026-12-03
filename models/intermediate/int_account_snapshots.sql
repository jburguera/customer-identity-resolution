-- One row per account and snapshot (up to snapshot_date), the three systems in one shape,
-- with contact values normalized (SPEC 6.2). Raw values are kept next to them for data quality.
with unioned as (
    select
        snapshot_date, source_system, account_id,
        concat_ws(' ', first_name, last_name) as name_raw,
        email as email_raw, phone as phone_raw, null as doc_raw,
        postal_code, created_at, false as is_organization
    from {{ ref('stg_webshop_accounts') }}

    union all

    select
        snapshot_date, source_system, account_id,
        full_name, email, phone, doc_id,
        postal_code, created_at, false
    from {{ ref('stg_pos_customers') }}

    union all

    select
        snapshot_date, source_system, account_id,
        legal_name, email, phone, doc_id,
        postal_code, created_at, contact_type = 'company'
    from {{ ref('stg_erp_contacts') }}
)

select
    snapshot_date,
    source_system,
    account_id,
    source_system || ':' || account_id as account_key,
    name_raw,
    {{ normalize_name('name_raw') }} as name_norm,
    email_raw,
    {{ normalize_email('email_raw') }} as email_norm,
    phone_raw,
    {{ normalize_phone('phone_raw') }} as phone_norm,
    doc_raw,
    {{ normalize_document('doc_raw') }} as doc_norm,
    {{ is_valid_document(normalize_document('doc_raw')) }} as doc_is_valid,
    nullif(trim(postal_code), '') as postal_code,
    created_at,
    is_organization
from unioned
