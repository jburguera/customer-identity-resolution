-- SPEC 6.8: every id ever issued is the id of some account standing alone, so any old id
-- resolves to the current one through that account.
select
    account_key,
    {{ person_id('account_key') }} as issued_person_id,
    person_id as current_person_id,
    {{ person_id('account_key') }} <> person_id as is_redirected
from {{ ref('bridge_account_person') }}
