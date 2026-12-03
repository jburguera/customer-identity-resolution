{{ config(severity='warn') }}
-- SPEC 6.8 (warning): a person with two different valid, non-placeholder documents
-- probably joins two real people. Zero rows expected.
select b.person_id, count(distinct a.doc_norm) as documents
from {{ ref('bridge_account_person') }} as b
inner join {{ ref('int_accounts') }} as a on a.account_key = b.account_key
where a.doc_is_valid
    and a.doc_norm not in (select value from {{ ref('dq_placeholder_values') }} where kind = 'doc')
group by b.person_id
having count(distinct a.doc_norm) > 1
