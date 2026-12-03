-- SPEC 8: hits against the ground truth, counted in pairs of person accounts.
-- Precision: of the pairs we joined, how many are right. Recall: of the real pairs, how many we found.
with counts as (
    select
        (select count(distinct true_person_id) from {{ ref('eval_account_truth') }}) as true_persons,
        count(*) filter (where is_true_pair) as true_pairs,
        count(*) filter (where is_predicted_pair) as predicted_pairs,
        count(*) filter (where is_true_pair and is_predicted_pair) as tp,
        count(*) filter (where is_predicted_pair and not is_true_pair) as fp,
        count(*) filter (where is_true_pair and not is_predicted_pair) as fn
    from {{ ref('eval_pairs') }}
)

select
    {{ snapshot_date() }} as snapshot_date,
    *,
    round(tp / nullif(predicted_pairs, 0), 4) as pair_precision,
    round(tp / nullif(true_pairs, 0), 4) as pair_recall
from counts
