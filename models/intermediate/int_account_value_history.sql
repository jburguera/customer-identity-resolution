-- SPEC 6.5: every normalized email, phone and document a person account has had,
-- with the first and last snapshot it was seen in. Rules match against any of them,
-- so a changed email does not split what was already joined.
with values_seen as (
    select s.account_key, 'email' as kind, s.email_norm as value, true as is_valid, s.snapshot_date
    from {{ ref('int_account_snapshots') }} as s
    where s.email_norm is not null

    union all

    select s.account_key, 'phone', s.phone_norm, true, s.snapshot_date
    from {{ ref('int_account_snapshots') }} as s
    where s.phone_norm is not null

    union all

    select s.account_key, 'doc', s.doc_norm, s.doc_is_valid, s.snapshot_date
    from {{ ref('int_account_snapshots') }} as s
    where s.doc_norm is not null
)

select
    v.account_key,
    v.kind,
    v.value,
    v.is_valid,
    min(v.snapshot_date) as first_seen_snapshot,
    max(v.snapshot_date) as last_seen_snapshot
from values_seen as v
-- only accounts that are person accounts today
inner join {{ ref('int_accounts') }} as a
    on a.account_key = v.account_key
    and a.is_person
group by all
