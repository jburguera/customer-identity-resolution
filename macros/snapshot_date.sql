{# The snapshot being built, as a DATE. Fails early if the variable is missing. #}
{% macro snapshot_date() -%}
  {%- set value = var('snapshot_date') -%}
  {%- if value is none -%}
    {{ exceptions.raise_compiler_error("Pass --vars '{snapshot_date: YYYY-MM-DD}' (make build does it for you)") }}
  {%- endif -%}
  date '{{ value }}'
{%- endmacro %}

{# Snapshot folder of a file read with filename=true: data/<folder>/<snapshot>/x.csv #}
{% macro snapshot_from_filename(filename_column='filename', folder='raw') -%}
  cast(regexp_extract({{ filename_column }}, '{{ folder }}/([^/]+)/', 1) as date)
{%- endmacro %}
