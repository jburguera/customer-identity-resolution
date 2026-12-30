-- For each pair only the most recent reviewer decision counts
select
    account_key_a || '|' || account_key_b as pair_key,
    account_key_a,
    account_key_b,
    decision,
    decided_by,
    decided_at,
    note
from {{ ref('stg_merge_decisions') }}
qualify row_number() over (
    partition by account_key_a, account_key_b
    order by decided_at desc, decision  -- same moment: keep_apart wins, the safer one
) = 1
