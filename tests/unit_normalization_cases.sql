-- Normalization cases worked out by hand. Returns the cases whose result differs from the expected one.
with cases (kind, input, expected, expected_valid) as (
    values
        ('email', '  Ana.Ruiz+bici@Correo-G.example ', 'anaruiz@correo-g.example', null),
        ('email', 'Ana.Ruiz@correo.example', 'ana.ruiz@correo.example', null),
        ('email', 'sin arroba', null, null),
        ('phone', '+34 012 345 678', '012345678', null),
        ('phone', '0034012345678', '012345678', null),
        ('phone', '012-345-678', '012345678', null),
        ('phone', '34012345678', '012345678', null),
        ('phone', '12345678', null, null),
        ('doc', ' 99.123.456-b ', '99123456B', true),
        ('doc', '99123456A', '99123456A', false),
        ('doc', '9912345B', '9912345B', false),
        ('name', 'Íñigo  Núñez-Ibáñez', 'inigo nunez ibanez', null)
),

results as (
    select
        *,
        case kind
            when 'email' then {{ normalize_email('input') }}
            when 'phone' then {{ normalize_phone('input') }}
            when 'doc' then {{ normalize_document('input') }}
            when 'name' then {{ normalize_name('input') }}
        end as actual,
        {{ is_valid_document(normalize_document('input')) }} as actual_valid
    from cases
)

select *
from results
where actual is distinct from expected
    or (kind = 'doc' and actual_valid is distinct from expected_valid)
