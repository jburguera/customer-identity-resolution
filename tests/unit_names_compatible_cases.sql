-- Eleven name pairs worked out by hand. Returns the pairs whose result differs from the expected one.
with cases (name_a, name_b, expected) as (
    values
        ('Ana Ruiz Ortega', 'ANA  RUIZ', true),
        ('José María García López', 'Jose Maria Garcia', true),
        ('Ana García López', 'Ana Garica', true),
        ('Íñigo Núñez-Ibáñez Peña', 'Inigo Nunez Ibanez', true),
        ('Ana López', 'Ana Lpoez', true),
        ('Antonio Ruiz Ortega', 'Antonio Ruiz Ortega', true),
        ('Laura Pérez Gil', 'Marta Pérez Gil', false),
        ('María García Soto', 'Mario García Soto', false),
        ('Juan López Vega', 'Joan López Vega', false),
        ('Ana Ruiz Ortega', 'Luis Sanz Mora', false),
        ('Ana', 'Ana Ruiz', false)
),

normalized as (
    select
        *,
        {{ normalize_name('name_a') }} as norm_a,
        {{ normalize_name('name_b') }} as norm_b
    from cases
)

select *
from normalized
where {{ names_compatible('norm_a', 'norm_b') }} is distinct from expected
