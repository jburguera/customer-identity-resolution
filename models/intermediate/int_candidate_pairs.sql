-- SPEC 6.6: pairs of person accounts worth looking at, and what the machine does with each.
-- A pair is a candidate if it shares a usable email, phone or document from the value history
-- (valid and not a placeholder), or has today the same full name and postal code.
with usable_values as (
    select h.account_key, h.kind, h.value
    from {{ ref('int_account_value_history') }} as h
    where h.is_valid
        and not exists (
            select 1 from {{ ref('dq_placeholder_values') }} as p
            where p.kind = h.kind and p.value = h.value
        )
),

shared_values as (
    -- one row per pair; the smaller account_key always goes first
    select
        v1.account_key as account_key_a,
        v2.account_key as account_key_b,
        min(v1.value) filter (where v1.kind = 'doc') as shared_doc,
        min(v1.value) filter (where v1.kind = 'email') as shared_email,
        min(v1.value) filter (where v1.kind = 'phone') as shared_phone
    from usable_values as v1
    inner join usable_values as v2
        on v2.kind = v1.kind
        and v2.value = v1.value
        and v2.account_key > v1.account_key
    group by all
),

person_accounts as (
    select * from {{ ref('int_accounts') }} where is_person
),

same_name_postal as (
    select a1.account_key as account_key_a, a2.account_key as account_key_b
    from person_accounts as a1
    inner join person_accounts as a2
        on a2.name_norm = a1.name_norm
        and a2.postal_code = a1.postal_code
        and a2.account_key > a1.account_key
),

pairs as (
    select
        coalesce(s.account_key_a, n.account_key_a) as account_key_a,
        coalesce(s.account_key_b, n.account_key_b) as account_key_b,
        s.shared_doc,
        s.shared_email,
        s.shared_phone,
        n.account_key_a is not null as same_name_postal
    from shared_values as s
    full outer join same_name_postal as n
        on n.account_key_a = s.account_key_a
        and n.account_key_b = s.account_key_b
),

usable_docs as (
    select account_key, value from usable_values where kind = 'doc'
),

flagged as (
    select
        p.*,
        a.name_norm as name_a,
        b.name_norm as name_b,
        {{ names_compatible('a.name_norm', 'b.name_norm') }} as names_compatible,
        -- both have a usable document and none in common
        p.shared_doc is null
            and exists (select 1 from usable_docs as d where d.account_key = p.account_key_a)
            and exists (select 1 from usable_docs as d where d.account_key = p.account_key_b)
            as doc_conflict
    from pairs as p
    inner join person_accounts as a on a.account_key = p.account_key_a
    inner join person_accounts as b on b.account_key = p.account_key_b
),

classified as (
    -- first rule that applies wins (SPEC 6.6 table, in order)
    select
        *,
        case
            when names_compatible and coalesce(shared_doc, shared_email, shared_phone) is not null
                and not doc_conflict then
                case
                    when shared_doc is not null then 'R1_doc'
                    when shared_email is not null then 'R2_email'
                    else 'R3_phone'
                end
            when names_compatible and coalesce(shared_email, shared_phone) is not null
                and doc_conflict then 'doc_conflict'
            when shared_email is not null and not names_compatible then 'W1_shared_email'
            when shared_phone is not null and not names_compatible then 'W2_shared_phone'
            when shared_doc is not null and not names_compatible then 'W4_shared_doc'
            when same_name_postal then 'W3_same_name_postal'
        end as rule_label
    from flagged
)

select
    account_key_a || '|' || account_key_b as pair_key,
    account_key_a,
    account_key_b,
    case when starts_with(rule_label, 'R') then 'auto' else 'review' end as pair_class,
    rule_label,
    shared_doc,
    shared_email,
    shared_phone,
    same_name_postal,
    names_compatible,
    doc_conflict,
    name_a,
    name_b
from classified
