-- Synthetic finance costs, normalized at transaction grain.
select
    case when {{ finance_record_id_is_valid('record_id') }}
        then cast(record_id as integer)
        else error('invalid record_id format or INTEGER range')
    end as record_id,
    cast(month as date) as month,
    trim(cost_center) as cost_center,
    trim(category) as category,
    case when {{ finance_amount_is_valid('amount_brl') }}
        then cast(amount_brl as decimal(18, 2))
        else error('invalid amount_brl format or precision')
    end as amount_brl,
    trim(source_system) as source_system
from {{ ref('finance_costs') }}
