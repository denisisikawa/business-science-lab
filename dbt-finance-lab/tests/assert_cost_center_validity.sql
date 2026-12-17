-- Monthly policy: [valid_from, valid_to), with NULL valid_to meaning open-ended.
-- Preserve raw strings: no timestamp truncation or implicit repair of interval dates.
with parsed as (
    select *, try_cast(valid_from as date) as from_date, try_cast(valid_to as date) as to_date
    from {{ ref('finance_cost_center_validity') }}
), definitions as (
    select *, coalesce(
        cost_center is not null and trim(cost_center) <> '' and cost_center = trim(cost_center)
        and valid_from is not null and regexp_full_match(valid_from, '[0-9]{4}-[0-9]{2}-01')
        and from_date is not null and year(from_date) between 1 and 9999
        and (valid_to is null or (
            regexp_full_match(valid_to, '[0-9]{4}-[0-9]{2}-01')
            and to_date is not null and year(to_date) between 1 and 9999
            and to_date > from_date
        )), false
    ) as valid_definition
    from parsed
), valid_periods as (
    select * from definitions where valid_definition
), definition_issues as (
    select 'invalid_validity_definition' as issue, cost_center, from_date as month
    from definitions where not valid_definition
), duplicate_issues as (
    select 'duplicate_validity_start' as issue, cost_center, min(from_date) as month
    from parsed group by cost_center, valid_from having count(*) > 1
), catalog_issues as (
    select distinct 'unknown_validity_center' as issue, p.cost_center, p.from_date as month
    from parsed p
    where not exists (
        select 1 from {{ ref('finance_cost_centers') }} c where c.cost_center = p.cost_center
    )
), overlap_issues as (
    select distinct 'overlapping_validity' as issue, a.cost_center, a.from_date as month
    from valid_periods a join valid_periods b
      on a.cost_center = b.cost_center and a.from_date < b.from_date
     and (a.to_date is null or b.from_date < a.to_date)
), transaction_issues as (
    select 'missing_or_ambiguous_transaction_validity' as issue, t.cost_center, t.month
    from {{ ref('stg_finance_costs') }} t
    left join valid_periods p on p.cost_center = t.cost_center
      and t.month >= p.from_date and (p.to_date is null or t.month < p.to_date)
    group by t.record_id, t.cost_center, t.month
    having count(p.cost_center) <> 1
), scope_issues as (
    select 'missing_or_ambiguous_scope_validity' as issue, s.cost_center, s.month
    from {{ ref('finance_reporting_scope') }} s
    left join valid_periods p on p.cost_center = s.cost_center
      and s.month >= p.from_date and (p.to_date is null or s.month < p.to_date)
    group by s.cost_center, s.month, s.category
    having count(p.cost_center) <> 1
)
select * from definition_issues
union all select * from duplicate_issues
union all select * from catalog_issues
union all select * from overlap_issues
union all select * from transaction_issues
union all select * from scope_issues
