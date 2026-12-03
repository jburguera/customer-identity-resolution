-- B4 acceptance: no person_id shared by two different anchors (a hash clash would merge them).
select person_id, count(distinct anchor_account_key) as anchors
from {{ ref('bridge_account_person') }}
group by person_id
having count(distinct anchor_account_key) > 1
