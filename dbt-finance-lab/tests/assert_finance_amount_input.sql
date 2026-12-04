select record_id
from {{ ref('finance_costs') }}
where not {{ finance_amount_is_valid('amount_brl') }}
