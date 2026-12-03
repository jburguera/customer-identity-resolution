{# Normalization rules of SPEC 6.2. Each macro returns NULL when nothing usable is left. #}

{# Lower case, no spaces; provider rules (dots, +suffix) come from the
   email_provider_rules seed so they are data, not code. #}
{% macro normalize_email(email) -%}
  (
    select case
      when not regexp_full_match(e.addr, '[^@]+@[^@]+\.[^@]+') then null
      else
        replace(
          case when r.strip_plus_suffix then split_part(e.local_part, '+', 1) else e.local_part end,
          '.',
          case when r.ignore_dots then '' else '.' end
        ) || '@' || e.domain
    end
    from (
      select
        lower(regexp_replace(coalesce({{ email }}, ''), '\s', '', 'g')) as addr,
        split_part(addr, '@', 1) as local_part,
        split_part(addr, '@', 2) as domain
    ) as e
    left join {{ ref('email_provider_rules') }} as r on r.domain = e.domain
  )
{%- endmacro %}

{# Digits only; drop the 0034 / 34 country prefix; valid only with 9 digits #}
{% macro normalize_phone(phone) -%}
  (
    select case when length(n) = 9 then n end
    from (
      select case
        when length(d) = 13 and starts_with(d, '0034') then substr(d, 5)
        when length(d) = 11 and starts_with(d, '34') then substr(d, 3)
        else d
      end as n
      from (select regexp_replace(coalesce({{ phone }}, ''), '[^0-9]', '', 'g') as d)
    )
  )
{%- endmacro %}

{# Upper case, no spaces, dots or dashes. Validity is a separate check. #}
{% macro normalize_document(doc) -%}
  nullif(upper(regexp_replace(coalesce({{ doc }}, ''), '[\s.\-]', '', 'g')), '')
{%- endmacro %}

{# 8 digits + the check letter at position (number % 23) of the official table #}
{% macro is_valid_document(doc_normalized) -%}
  {#- CASE, not AND: the number is only read once the shape is known to be right -#}
  case
    when regexp_full_match({{ doc_normalized }}, '[0-9]{8}[A-Z]')
      then right({{ doc_normalized }}, 1) = substr(
        'TRWAGMYFPDXBNJZSQVHLCKE',
        cast(left({{ doc_normalized }}, 8) as integer) % 23 + 1,
        1
      )
    else false
  end
{%- endmacro %}

{# Lower case, no accents, anything that is not a letter becomes a space, single spaces #}
{% macro normalize_name(name) -%}
  nullif(
    trim(regexp_replace(
      regexp_replace(lower(strip_accents(coalesce({{ name }}, ''))), '[^a-z]', ' ', 'g'),
      ' +', ' ', 'g'
    )),
    ''
  )
{%- endmacro %}
