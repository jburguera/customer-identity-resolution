{# SPEC 6.8: a person's id depends only on which account is its anchor, never on contact data #}
{% macro person_id(account_key) -%}
  'P-' || upper(substr(sha256({{ account_key }}), 1, 12))
{%- endmacro %}
