-- Domains specific to this synthetic monthly transaction contract.
-- Types/not-null alone permit empty text and non-month-start dates.
select record_id, month, cost_center, category, source_system
from {{ ref('stg_finance_costs') }}
where record_id is null or record_id <= 0
   or month is null or month <> cast(date_trunc('month', month) as date)
   or cost_center is null or trim(cost_center) = ''
   or category is null or trim(category) = ''
   or source_system is null or trim(source_system) = ''
