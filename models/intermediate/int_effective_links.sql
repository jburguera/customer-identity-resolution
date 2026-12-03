-- SPEC 6.7: effective links = auto pairs without keep_apart + pairs with a merge decision
select
    c.pair_key,
    c.account_key_a,
    c.account_key_b,
    c.rule_label,
    'rule' as link_origin
from {{ ref('int_candidate_pairs') }} as c
left join {{ ref('int_pair_decisions') }} as d on d.pair_key = c.pair_key
where c.pair_class = 'auto'
    and d.decision is distinct from 'keep_apart'

union all

select
    d.pair_key,
    d.account_key_a,
    d.account_key_b,
    coalesce(c.rule_label, 'manual_merge') as rule_label,
    'decision' as link_origin
from {{ ref('int_pair_decisions') }} as d
left join {{ ref('int_candidate_pairs') }} as c on c.pair_key = d.pair_key
where d.decision = 'merge'
    -- an auto pair confirmed by a merge is already linked above
    and c.pair_class is distinct from 'auto'
