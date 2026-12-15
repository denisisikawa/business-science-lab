{% macro finance_record_id_is_valid(expression) -%}
-- Canonical positive INTEGER key for this synthetic contract, before any cast.
-- Reject fractions, exponents, signs, padding and aliases such as 01 -> 1.
({{ expression }} is not null
 and regexp_full_match({{ expression }}, '[1-9][0-9]{0,9}')
 and try_cast({{ expression }} as bigint) between 1 and 2147483647)
{%- endmacro %}
