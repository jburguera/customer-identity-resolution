-- SPEC 6.8: which person each person account belongs to. The groups come from
-- int_account_groups (effective links, chains included); here each group gets its anchor,
-- the oldest account (ties: smallest source_system, account_id), and the anchor gives the id.
with grouped as (
    select
        a.account_key,
        a.source_system,
        a.account_id,
        a.created_at,
        g.group_key
    from {{ ref('int_account_groups') }} as g
    inner join {{ ref('int_accounts') }} as a on a.account_key = g.account_key
),

anchors as (
    select group_key, account_key as anchor_account_key
    from grouped
    qualify row_number() over (
        partition by group_key
        order by created_at, source_system, account_id
    ) = 1
)

select
    g.account_key,
    g.source_system,
    g.account_id,
    {{ person_id('n.anchor_account_key') }} as person_id,
    n.anchor_account_key,
    g.account_key = n.anchor_account_key as is_anchor
from grouped as g
inner join anchors as n on n.group_key = g.group_key
