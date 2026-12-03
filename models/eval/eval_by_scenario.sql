-- Real and found pairs per scenario of the true person (only scenarios that have real pairs).
select
    {{ snapshot_date() }} as snapshot_date,
    scenario_a as scenario,
    count(*) as true_pairs,
    count(*) filter (where is_predicted_pair) as found_pairs,
    count(*) filter (where not is_predicted_pair) as missed_pairs
from {{ ref('eval_pairs') }}
where is_true_pair
group by scenario_a
