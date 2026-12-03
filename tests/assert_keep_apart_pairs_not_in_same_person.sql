-- SPEC 6.8: a pair a reviewer said to keep apart must never end up in the same person
-- (it could still happen through a chain of other links). Zero rows expected.
select d.pair_key, ba.person_id
from {{ ref('int_pair_decisions') }} as d
inner join {{ ref('bridge_account_person') }} as ba on ba.account_key = d.account_key_a
inner join {{ ref('bridge_account_person') }} as bb on bb.account_key = d.account_key_b
where d.decision = 'keep_apart'
    and ba.person_id = bb.person_id
