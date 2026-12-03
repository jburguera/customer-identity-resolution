-- Ground truth of the snapshot being built, person accounts only
-- (organizations and test accounts have no true person).
select
    source_system || ':' || account_id as account_key,
    true_person_id,
    scenario
from {{ source('truth', 'account_truth') }}
where {{ snapshot_from_filename(folder='truth') }} = {{ snapshot_date() }}
    and nullif(true_person_id, '') is not null
