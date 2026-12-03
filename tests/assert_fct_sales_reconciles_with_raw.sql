-- SPEC 7: fct_sales must add up to the raw files to the cent, and keep every row.
with raw_sales as (
    select 'webshop' as source_system, count(*) as n, sum(cast(total_eur as decimal(12, 2))) as total_eur
    from {{ source('raw', 'webshop_orders') }}
    where {{ snapshot_from_filename() }} = {{ snapshot_date() }}
    union all
    select 'pos', count(*), sum(cast(total_eur as decimal(12, 2)))
    from {{ source('raw', 'pos_tickets') }}
    where {{ snapshot_from_filename() }} = {{ snapshot_date() }}
),

modeled as (
    select source_system, count(*) as n, sum(total_eur) as total_eur
    from {{ ref('fct_sales') }}
    group by source_system
)

select r.source_system, r.n as raw_rows, m.n as model_rows, r.total_eur as raw_eur, m.total_eur as model_eur
from raw_sales as r
full outer join modeled as m on m.source_system = r.source_system
where r.n is distinct from m.n
    or r.total_eur is distinct from m.total_eur
