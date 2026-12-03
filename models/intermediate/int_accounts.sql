-- Every account as it is in the snapshot being built, flagged as organization,
-- excluded (test/internal) or person. Only person accounts take part in identity rules.
with current_snapshot as (
    select *
    from {{ ref('int_account_snapshots') }}
    where snapshot_date = {{ snapshot_date() }}
)

select
    a.*,
    x.account_id is not null as is_excluded,
    not a.is_organization and x.account_id is null as is_person
from current_snapshot as a
left join {{ ref('excluded_accounts') }} as x
    on x.source_system = a.source_system
    and x.account_id = a.account_id
