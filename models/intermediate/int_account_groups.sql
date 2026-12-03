-- Which person accounts end up together through effective links, also in chains
-- (A-B and B-C put A, B and C together). The review queue needs it to skip pairs already joined.
-- group_key is just the smallest account_key reached; the real person_id is not built here.
with recursive edges as (
    select account_key_a as from_key, account_key_b as to_key from {{ ref('int_effective_links') }}
    union
    select account_key_b, account_key_a from {{ ref('int_effective_links') }}
),

reach (account_key, reached_key) as (
    select account_key, account_key
    from {{ ref('int_accounts') }}
    where is_person

    union

    select r.account_key, e.to_key
    from reach as r
    inner join edges as e on e.from_key = r.reached_key
)

select account_key, min(reached_key) as group_key
from reach
group by account_key
