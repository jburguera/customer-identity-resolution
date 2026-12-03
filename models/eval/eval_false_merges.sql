-- Pairs we joined into one person that really are two people.
select
    account_key_a || '|' || account_key_b as pair_key,
    account_key_a,
    account_key_b,
    person_id_a as person_id,
    true_person_id_a,
    true_person_id_b,
    scenario_a,
    scenario_b
from {{ ref('eval_pairs') }}
where is_predicted_pair and not is_true_pair
