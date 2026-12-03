-- The real figures of the snapshot just built, one row per metric.
-- A test compares them with the expected_figures seed (SPEC 8).
with accounts as (
    select * from {{ ref('int_accounts') }}
),

placeholder_current as (
    -- person accounts whose current value of each kind is a placeholder
    select p.kind, count(*) as n
    from accounts as a
    inner join {{ ref('dq_placeholder_values') }} as p
        on (p.kind = 'email' and p.value = a.email_norm)
        or (p.kind = 'phone' and p.value = a.phone_norm)
        or (p.kind = 'doc' and p.value = a.doc_norm)
    where a.is_person
    group by p.kind
),

figures as (
    select 'raw_accounts_total' as metric, count(*) as value from accounts
    union all select 'person_accounts', count(*) filter (where is_person) from accounts
    union all select 'organizations', count(*) filter (where is_organization) from accounts
    union all select 'excluded_accounts', count(*) filter (where is_excluded) from accounts
    union all select 'invalid_documents', count(*) from {{ ref('dq_invalid_documents') }}
    union all select 'placeholder_values', count(*) from {{ ref('dq_placeholder_values') }}
    union all select 'placeholder_accounts_email', coalesce(sum(n) filter (where kind = 'email'), 0) from placeholder_current
    union all select 'placeholder_accounts_doc', coalesce(sum(n) filter (where kind = 'doc'), 0) from placeholder_current
    union all select 'placeholder_accounts_phone', coalesce(sum(n) filter (where kind = 'phone'), 0) from placeholder_current
    union all
    select 'accounts_with_email_history', count(*)
    from (
        select account_key
        from {{ ref('int_account_value_history') }}
        where kind = 'email'
        group by account_key
        having count(*) >= 2
    )
)

select
    {{ snapshot_date() }} as snapshot_date,
    metric,
    cast(value as bigint) as value
from figures
