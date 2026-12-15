select record_id
from {{ ref('finance_costs') }}
where not {{ finance_record_id_is_valid('record_id') }}
