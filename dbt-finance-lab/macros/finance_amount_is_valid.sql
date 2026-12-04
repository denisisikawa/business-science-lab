{% macro finance_amount_is_valid(expression) -%}
-- Exact BRL input: optional minus, 1..16 integer digits, optional 1..2 decimals.
-- No scientific notation, separators, surrounding whitespace or implicit rounding.
({{ expression }} is not null and regexp_full_match({{ expression }}, '-?[0-9]{1,16}([.][0-9]{1,2})?'))
{%- endmacro %}
