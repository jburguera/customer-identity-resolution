-- How much the business picture changes once accounts are joined into persons.
-- Revenue = net amount of the sales that have a person (anonymous sales cannot be attributed).
with person_sales as (
    select
        s.person_id,
        sum(s.net_amount_eur) as net_amount_eur,
        count(distinct s.account_key) as accounts_with_sales
    from {{ ref('fct_sales') }} as s
    where s.person_id is not null
    group by s.person_id
),

ranked as (
    select
        ps.*,
        p.account_count,
        row_number() over (order by ps.net_amount_eur desc, ps.person_id) as revenue_rank
    from person_sales as ps
    inner join {{ ref('dim_person') }} as p on p.person_id = ps.person_id
)

select
    (select count(*) from {{ ref('dim_person') }}) as persons_total,
    (select count(*) from {{ ref('dim_person') }} where account_count >= 2) as persons_multi_account,
    sum(net_amount_eur) as revenue_with_person_eur,
    sum(net_amount_eur) filter (where account_count >= 2) as revenue_multi_account_eur,
    round(sum(net_amount_eur) filter (where account_count >= 2) / sum(net_amount_eur), 4)
        as revenue_multi_account_share,
    -- top 100 persons by revenue whose sales were spread over two or more accounts
    count(*) filter (where revenue_rank <= 100 and accounts_with_sales >= 2) as top100_with_split_sales
from ranked
