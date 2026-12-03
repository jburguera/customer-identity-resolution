-- One row per sale of the webshop and the stores, with its person. No person when the
-- sale is anonymous or belongs to an excluded (test/internal) account.
with sales as (
    select
        source_system, sale_id, account_id, sold_at, total_eur,
        status = 'refunded' as is_refunded,
        'order' as sale_kind,
        null as store_code
    from {{ ref('stg_webshop_orders') }}

    union all

    select
        source_system, sale_id, account_id, sold_at, total_eur,
        false,
        kind,
        store_code
    from {{ ref('stg_pos_tickets') }}
)

select
    s.source_system || ':' || s.sale_id as sale_key,
    s.source_system,
    s.sale_id,
    case when s.account_id is not null then s.source_system || ':' || s.account_id end as account_key,
    b.person_id,
    s.sold_at,
    s.sale_kind,
    s.store_code,
    s.is_refunded,
    s.total_eur,
    cast(case when s.is_refunded then 0 else s.total_eur end as decimal(12, 2)) as net_amount_eur
from sales as s
-- excluded accounts are not in the bridge, so their sales keep the account but get no person
left join {{ ref('bridge_account_person') }} as b
    on b.account_key = s.source_system || ':' || s.account_id
