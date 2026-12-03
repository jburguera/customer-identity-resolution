-- Reviewer decisions of the snapshot being built only (SPEC 6.5): each extract is the full list.
-- Pairs are stored with the smaller account_key first, so (a, b) and (b, a) are the same pair.
with decisions as (
    select
        a_source || ':' || a_account_id as key_1,
        b_source || ':' || b_account_id as key_2,
        decision,
        decided_by,
        cast(decided_at as timestamp) as decided_at,
        note
    from {{ source('raw', 'merge_decisions') }}
    where {{ snapshot_from_filename() }} = {{ snapshot_date() }}
)

select
    least(key_1, key_2) as account_key_a,
    greatest(key_1, key_2) as account_key_b,
    decision,
    decided_by,
    decided_at,
    note
from decisions
