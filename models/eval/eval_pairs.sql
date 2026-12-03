-- Every pair of person accounts that is a true pair (same true person), a predicted pair
-- (same person_id), or both. Pairs are stored with the smaller account_key first.
with accounts as (
    select t.account_key, t.true_person_id, t.scenario, b.person_id
    from {{ ref('eval_account_truth') }} as t
    full outer join {{ ref('bridge_account_person') }} as b on b.account_key = t.account_key
)

select
    a.account_key as account_key_a,
    b.account_key as account_key_b,
    a.true_person_id = b.true_person_id as is_true_pair,
    a.person_id = b.person_id as is_predicted_pair,
    a.true_person_id as true_person_id_a,
    b.true_person_id as true_person_id_b,
    a.scenario as scenario_a,
    b.scenario as scenario_b,
    a.person_id as person_id_a,
    b.person_id as person_id_b
from accounts as a
inner join accounts as b
    on a.account_key < b.account_key
    and (a.true_person_id = b.true_person_id or a.person_id = b.person_id)
