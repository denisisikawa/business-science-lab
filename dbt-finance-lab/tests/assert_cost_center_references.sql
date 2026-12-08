-- Independent fictional cost-center catalog; no labels inferred from transactions.
with catalog_issues as (
    select 'invalid_catalog' as issue, cost_center
    from {{ ref('finance_cost_centers') }}
    group by cost_center
    having count(*) <> 1
        or cost_center is null or trim(cost_center) = ''
        or cost_center <> trim(cost_center)
        or max(case when cost_center_name is null or trim(cost_center_name) = '' then 1 else 0 end) = 1
), transaction_issues as (
    select distinct 'unknown_transaction_center' as issue, t.cost_center
    from {{ ref('stg_finance_costs') }} t
    where not exists (
        select 1 from {{ ref('finance_cost_centers') }} c where c.cost_center = t.cost_center
    )
), scope_issues as (
    select distinct 'unknown_reporting_center' as issue, s.cost_center
    from {{ ref('finance_reporting_scope') }} s
    where not exists (
        select 1 from {{ ref('finance_cost_centers') }} c where c.cost_center = s.cost_center
    )
)
select * from catalog_issues
union all select * from transaction_issues
union all select * from scope_issues
