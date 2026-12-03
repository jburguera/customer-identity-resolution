-- SPEC 8: every expected figure of this snapshot must match the real one exactly,
-- and every real figure must have an expected value.
with expected as (
    select metric, expected
    from {{ ref('expected_figures') }}
    where snapshot_date = {{ snapshot_date() }}
)

select
    coalesce(e.metric, m.metric) as metric,
    e.expected,
    m.value as actual
from expected as e
full outer join {{ ref('metric_figures') }} as m on m.metric = e.metric
where e.expected is distinct from m.value
