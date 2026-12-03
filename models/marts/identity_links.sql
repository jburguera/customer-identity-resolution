-- One row per effective link: why two accounts are together, the shared value behind it,
-- and whether a rule or a reviewer decision made it.
select
    l.pair_key,
    l.account_key_a,
    l.account_key_b,
    p.person_id,
    l.rule_label,
    l.link_origin,
    case
        when l.rule_label in ('R1_doc', 'W4_shared_doc') then 'doc'
        when l.rule_label in ('R2_email', 'W1_shared_email') then 'email'
        when l.rule_label in ('R3_phone', 'W2_shared_phone') then 'phone'
        when l.rule_label = 'W3_same_name_postal' then 'name_postal'
        -- doc_conflict pairs share an email or a phone
        when l.rule_label = 'doc_conflict' then
            case when c.shared_email is not null then 'email' else 'phone' end
        -- manual_merge: a reviewer joined two accounts no rule proposed, nothing shared
    end as shared_kind,
    case
        when l.rule_label in ('R1_doc', 'W4_shared_doc') then c.shared_doc
        when l.rule_label in ('R2_email', 'W1_shared_email') then c.shared_email
        when l.rule_label in ('R3_phone', 'W2_shared_phone') then c.shared_phone
        when l.rule_label = 'W3_same_name_postal' then c.name_a || ' / ' || a.postal_code
        when l.rule_label = 'doc_conflict' then coalesce(c.shared_email, c.shared_phone)
    end as shared_value,
    d.decided_by,
    d.decided_at
from {{ ref('int_effective_links') }} as l
inner join {{ ref('bridge_account_person') }} as p on p.account_key = l.account_key_a
left join {{ ref('int_candidate_pairs') }} as c on c.pair_key = l.pair_key
left join {{ ref('int_accounts') }} as a on a.account_key = l.account_key_a
left join {{ ref('int_pair_decisions') }} as d on d.pair_key = l.pair_key
