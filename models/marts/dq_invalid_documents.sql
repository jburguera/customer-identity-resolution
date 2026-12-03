-- Person accounts whose document is filled in but fails validation (SPEC 6.2).
-- They are never used to join accounts.
select
    account_key,
    source_system,
    account_id,
    doc_raw,
    doc_norm,
    case
        when regexp_full_match(doc_norm, '[0-9]{8}[A-Z]') then 'wrong_check_letter'
        else 'wrong_format'
    end as problem
from {{ ref('int_accounts') }}
where is_person
    and doc_norm is not null
    and not doc_is_valid
