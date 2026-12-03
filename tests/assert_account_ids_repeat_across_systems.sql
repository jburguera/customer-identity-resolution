-- SPEC 6.1: the bare account number identifies nothing. This test fails if no
-- webshop and pos accounts share a number, i.e. if the proof of the clash is gone.
select 'no account_id is shared between webshop and pos' as problem
from {{ ref('int_accounts') }}
having count(distinct account_id) filter (where source_system = 'webshop')
     + count(distinct account_id) filter (where source_system = 'pos')
     = count(distinct account_id) filter (where source_system in ('webshop', 'pos'))
