-- SPEC 6.4: values that must never be used to join accounts.
-- A value is a placeholder if it is in the placeholder_values list, or if more than
-- 3 person accounts use it and at least two of them have incompatible names
-- (the frequency guard catches junk nobody listed, such as 099999999).
with usage as (
    select distinct h.kind, h.value, h.account_key, a.name_norm
    from {{ ref('int_account_value_history') }} as h
    inner join {{ ref('int_accounts') }} as a on a.account_key = h.account_key
),

busy_values as (
    select kind, value
    from usage
    group by all
    having count(*) > 3
),

by_frequency as (
    select distinct u1.kind, u1.value
    from busy_values as b
    inner join usage as u1 on u1.kind = b.kind and u1.value = b.value
    inner join usage as u2
        on u2.kind = u1.kind
        and u2.value = u1.value
        and u2.account_key > u1.account_key
    where not {{ names_compatible('u1.name_norm', 'u2.name_norm') }}
),

placeholders as (
    select kind, value, 'list' as detected_by, reason
    from {{ ref('placeholder_values') }}

    union all

    select f.kind, f.value, 'frequency', 'Used by more than 3 person accounts with incompatible names'
    from by_frequency as f
    where not exists (
        select 1 from {{ ref('placeholder_values') }} as p
        where p.kind = f.kind and p.value = f.value
    )
)

select
    p.kind,
    p.value,
    p.detected_by,
    p.reason,
    count(u.account_key) as person_accounts
from placeholders as p
left join usage as u on u.kind = p.kind and u.value = p.value
group by all
