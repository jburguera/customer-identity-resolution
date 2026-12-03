-- SPEC 6.7: pairs a person has to look at. Review pairs with no decision yet whose two
-- accounts are not already in the same group. Both accounts' data side by side.
select
    c.pair_key,
    c.rule_label as reason,
    c.shared_email,
    c.shared_phone,
    c.shared_doc,
    c.same_name_postal,
    c.names_compatible,
    c.doc_conflict,
    a.account_key as account_key_a,
    a.name_raw as name_a,
    a.email_norm as email_a,
    a.phone_norm as phone_a,
    a.doc_norm as doc_a,
    a.postal_code as postal_code_a,
    a.created_at as created_at_a,
    b.account_key as account_key_b,
    b.name_raw as name_b,
    b.email_norm as email_b,
    b.phone_norm as phone_b,
    b.doc_norm as doc_b,
    b.postal_code as postal_code_b,
    b.created_at as created_at_b
from {{ ref('int_candidate_pairs') }} as c
inner join {{ ref('int_accounts') }} as a on a.account_key = c.account_key_a
inner join {{ ref('int_accounts') }} as b on b.account_key = c.account_key_b
inner join {{ ref('int_account_groups') }} as ga on ga.account_key = c.account_key_a
inner join {{ ref('int_account_groups') }} as gb on gb.account_key = c.account_key_b
left join {{ ref('int_pair_decisions') }} as d on d.pair_key = c.pair_key
where c.pair_class = 'review'
    and d.pair_key is null
    and ga.group_key <> gb.group_key
