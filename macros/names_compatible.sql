{# SPEC 6.3. Two normalized names are compatible when
   1) their first words match, and
   2) some other word of one matches some other word of the other.
   Two words match when jaro_winkler_similarity >= 0.93 (absorbs a swapped letter). #}
{% macro names_compatible(name_a, name_b, threshold=0.93) -%}
  coalesce(
    jaro_winkler_similarity(
      string_split({{ name_a }}, ' ')[1],
      string_split({{ name_b }}, ' ')[1]
    ) >= {{ threshold }}
    and len(list_filter(
      string_split({{ name_a }}, ' ')[2:],
      lambda wa: len(list_filter(
        string_split({{ name_b }}, ' ')[2:],
        lambda wb: jaro_winkler_similarity(wa, wb) >= {{ threshold }}
      )) > 0
    )) > 0,
    false
  )
{%- endmacro %}
