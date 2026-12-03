-- The real figures of the snapshot just built, one row per metric.
-- A test compares them with the expected_figures seed (SPEC 8).
with accounts as (
    select * from {{ ref('int_accounts') }}
),

placeholder_current as (
    -- person accounts whose current value of each kind is a placeholder
    select p.kind, count(*) as n
    from accounts as a
    inner join {{ ref('dq_placeholder_values') }} as p
        on (p.kind = 'email' and p.value = a.email_norm)
        or (p.kind = 'phone' and p.value = a.phone_norm)
        or (p.kind = 'doc' and p.value = a.doc_norm)
    where a.is_person
    group by p.kind
),

figures as (
    select 'raw_accounts_total' as metric, count(*) as value from accounts
    union all select 'person_accounts', count(*) filter (where is_person) from accounts
    union all select 'organizations', count(*) filter (where is_organization) from accounts
    union all select 'excluded_accounts', count(*) filter (where is_excluded) from accounts
    union all select 'invalid_documents', count(*) from {{ ref('dq_invalid_documents') }}
    union all select 'placeholder_values', count(*) from {{ ref('dq_placeholder_values') }}
    union all select 'placeholder_accounts_email', coalesce(sum(n) filter (where kind = 'email'), 0) from placeholder_current
    union all select 'placeholder_accounts_doc', coalesce(sum(n) filter (where kind = 'doc'), 0) from placeholder_current
    union all select 'placeholder_accounts_phone', coalesce(sum(n) filter (where kind = 'phone'), 0) from placeholder_current
    union all
    select 'accounts_with_email_history', count(*)
    from (
        select account_key
        from {{ ref('int_account_value_history') }}
        where kind = 'email'
        group by account_key
        having count(*) >= 2
    )
    -- B3: auto pairs before decisions, decisions read, and pending review pairs
    union all select 'pairs_auto_total', count(*) filter (where pair_class = 'auto') from {{ ref('int_candidate_pairs') }}
    union all select 'pairs_auto_r1_doc', count(*) filter (where rule_label = 'R1_doc') from {{ ref('int_candidate_pairs') }}
    union all select 'pairs_auto_r2_email', count(*) filter (where rule_label = 'R2_email') from {{ ref('int_candidate_pairs') }}
    union all select 'pairs_auto_r3_phone', count(*) filter (where rule_label = 'R3_phone') from {{ ref('int_candidate_pairs') }}
    union all select 'decisions_total', count(*) from {{ ref('stg_merge_decisions') }}
    union all select 'decisions_keep_apart', count(*) filter (where decision = 'keep_apart') from {{ ref('stg_merge_decisions') }}
    union all select 'decisions_merge', count(*) filter (where decision = 'merge') from {{ ref('stg_merge_decisions') }}
    union all select 'review_queue_pending', count(*) from {{ ref('review_queue') }}
    union all select 'review_queue_w1_shared_email', count(*) filter (where reason = 'W1_shared_email') from {{ ref('review_queue') }}
    union all select 'review_queue_w2_shared_phone', count(*) filter (where reason = 'W2_shared_phone') from {{ ref('review_queue') }}
    union all select 'review_queue_w3_same_name_postal', count(*) filter (where reason = 'W3_same_name_postal') from {{ ref('review_queue') }}
    union all select 'review_queue_w4_shared_doc', count(*) filter (where reason = 'W4_shared_doc') from {{ ref('review_queue') }}
    union all select 'review_queue_doc_conflict', count(*) filter (where reason = 'doc_conflict') from {{ ref('review_queue') }}
    -- B4: persons, links and sales
    union all select 'effective_links', count(*) from {{ ref('identity_links') }}
    union all select 'persons_resolved', count(*) from {{ ref('dim_person') }}
    union all select 'persons_multi_account', count(*) filter (where account_count >= 2) from {{ ref('dim_person') }}
    union all select 'max_accounts_per_person', max(account_count) from {{ ref('dim_person') }}
    union all select 'sales_total', count(*) from {{ ref('fct_sales') }}
    union all select 'sales_webshop', count(*) filter (where source_system = 'webshop') from {{ ref('fct_sales') }}
    union all select 'sales_pos', count(*) filter (where source_system = 'pos') from {{ ref('fct_sales') }}
    union all select 'sales_without_person', count(*) filter (where person_id is null) from {{ ref('fct_sales') }}
    -- B5: hits against the ground truth (computed in models/eval, the only place that reads it)
    union all select 'true_persons', true_persons from {{ ref('eval_pair_metrics') }}
    union all select 'eval_true_pairs', true_pairs from {{ ref('eval_pair_metrics') }}
    union all select 'eval_predicted_pairs', predicted_pairs from {{ ref('eval_pair_metrics') }}
    union all select 'eval_tp', tp from {{ ref('eval_pair_metrics') }}
    union all select 'eval_fp', fp from {{ ref('eval_pair_metrics') }}
    union all select 'eval_fn', fn from {{ ref('eval_pair_metrics') }}
)

select
    {{ snapshot_date() }} as snapshot_date,
    metric,
    cast(value as bigint) as value
from figures
