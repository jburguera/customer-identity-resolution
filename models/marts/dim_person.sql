-- SPEC 6.9: one row per person, the golden record. Each field comes from the first source
-- in its priority list that has a current, valid, non-placeholder value; within a source,
-- the most recently created account. Each field carries the source it came from.
with accounts as (
    select a.*, b.person_id, b.anchor_account_key
    from {{ ref('bridge_account_person') }} as b
    inner join {{ ref('int_accounts') }} as a on a.account_key = b.account_key
),

placeholders as (
    select kind, value from {{ ref('dq_placeholder_values') }}
),

candidates as (
    -- one row per account and field with a usable value; priority 1 wins
    select person_id, 'name' as field, trim(name_raw) as value, source_system, created_at, account_key,
        case source_system when 'erp' then 1 when 'webshop' then 2 when 'pos' then 3 end as priority
    from accounts
    where name_norm is not null

    union all
    select person_id, 'email', email_norm, source_system, created_at, account_key,
        case source_system when 'webshop' then 1 when 'erp' then 2 when 'pos' then 3 end
    from accounts
    where email_norm is not null
        and email_norm not in (select value from placeholders where kind = 'email')

    union all
    select person_id, 'phone', phone_norm, source_system, created_at, account_key,
        case source_system when 'pos' then 1 when 'webshop' then 2 when 'erp' then 3 end
    from accounts
    where phone_norm is not null
        and phone_norm not in (select value from placeholders where kind = 'phone')

    union all
    select person_id, 'doc', doc_norm, source_system, created_at, account_key,
        case source_system when 'erp' then 1 when 'pos' then 2 end
    from accounts
    where doc_is_valid
        and source_system in ('erp', 'pos')
        and doc_norm not in (select value from placeholders where kind = 'doc')

    union all
    select person_id, 'postal_code', postal_code, source_system, created_at, account_key,
        case source_system when 'erp' then 1 when 'webshop' then 2 when 'pos' then 3 end
    from accounts
    where postal_code is not null
),

chosen as (
    select person_id, field, value, source_system
    from candidates
    qualify row_number() over (
        partition by person_id, field
        order by priority, created_at desc, account_key
    ) = 1
),

persons as (
    select
        person_id,
        any_value(anchor_account_key) as anchor_account_key,
        count(*) as account_count,
        string_agg(distinct source_system, ',' order by source_system) as sources
    from accounts
    group by person_id
)

select
    p.person_id,
    p.anchor_account_key,
    p.account_count,
    p.sources,
    max(c.value) filter (where c.field = 'name') as name,
    max(c.source_system) filter (where c.field = 'name') as name_source,
    max(c.value) filter (where c.field = 'email') as email,
    max(c.source_system) filter (where c.field = 'email') as email_source,
    max(c.value) filter (where c.field = 'phone') as phone,
    max(c.source_system) filter (where c.field = 'phone') as phone_source,
    max(c.value) filter (where c.field = 'doc') as doc,
    max(c.source_system) filter (where c.field = 'doc') as doc_source,
    max(c.value) filter (where c.field = 'postal_code') as postal_code,
    max(c.source_system) filter (where c.field = 'postal_code') as postal_code_source
from persons as p
left join chosen as c on c.person_id = p.person_id
group by all
