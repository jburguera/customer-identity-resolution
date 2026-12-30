# Cómo funciona, pieza a pieza

Una página para entender el proyecto sin leer el código. Todos los datos son sintéticos.

## 1. Los datos

`generator/` inventa una tienda de bicicletas, Ciclos Ejemplo, con tres sistemas que guardan clientes cada uno a su manera: la tienda online (`webshop`), las tiendas físicas (`pos`) y el programa de facturación (`erp`). Escribe dos fotos de esos sistemas, con una semana de diferencia, en `data/raw/<fecha>/`.

Además apunta, aparte, quién es quién de verdad (`data/truth/`). Esa verdad solo la leen los modelos de evaluación; el resto del proyecto no la ve, y un test lo comprueba.

Los valores son seguros a propósito: correos bajo `.example`, teléfonos que empiezan por 0 y documentos que empiezan por 99, fuera de los formatos reales.

## 2. Lectura y limpieza (`models/staging`, `int_account_snapshots`)

Cada sistema se lee tal cual y se pone en la misma forma. Luego se limpia cada dato para que se pueda comparar:

- correo en minúsculas y sin espacios; en algunos dominios, sin puntos ni `+algo`;
- teléfono solo con cifras y sin prefijo de país;
- documento en mayúsculas, sin puntos ni guiones, y comprobando la letra de control;
- nombre en minúsculas, sin tildes ni signos.

Cada cuenta se identifica por sistema e identificador (`webshop:17`), porque el número solo se repite entre sistemas.

## 3. Qué cuentas cuentan (`int_accounts`, `dim_organization`)

Las empresas del programa de facturación van a `dim_organization` y las cuentas de prueba se apartan. El resto son cuentas de persona.

## 4. Historial y comodines (`int_account_value_history`, `dq_placeholder_values`)

De cada cuenta se guardan todos los correos, teléfonos y documentos que ha tenido en las fotos hasta hoy. Así, un cambio de correo no rompe una unión que ya existía.

Los valores que no identifican a nadie (un "sin email" tecleado en tienda, un documento de relleno) se descartan, por lista o porque los comparten muchas cuentas con nombres que no encajan.

## 5. Pares candidatos y reglas (`int_candidate_pairs`)

Se buscan parejas de cuentas que comparten un correo, un teléfono o un documento, o que se llaman igual y viven en el mismo código postal. Cada pareja recibe una clase:

- **Unión automática** si los nombres son compatibles, comparten un dato fuerte y no tienen documentos distintos. La etiqueta dice cuál: documento (`R1_doc`), correo (`R2_email`) o teléfono (`R3_phone`).
- **Revisión** en cualquier otro caso, con el motivo.

Dos nombres son compatibles si empiezan por el mismo nombre de pila y comparten algún apellido, admitiendo una errata ("Garica" vale por "García").

## 6. Decisiones de una persona (`int_pair_decisions`, `review_queue`)

Lo dudoso va a `review_queue`. Una persona lo mira y anota en `merge_decisions.csv` si las cuentas son la misma persona (`merge`) o no (`keep_apart`). Manda la decisión más reciente de cada par. Un `keep_apart` también sirve para deshacer una unión automática equivocada.

## 7. Personas e identificador (`int_effective_links`, `int_account_groups`, `bridge_account_person`)

Los enlaces que valen son las uniones automáticas que nadie ha separado, más las que una persona ha pedido unir. Las cuentas enlazadas, también en cadena (A con B y B con C), forman una persona.

La cuenta más antigua del grupo es el ancla, y de ella sale el `person_id`. Si cambia un correo, el identificador no cambia. `person_id_redirect` permite traducir cualquier identificador antiguo al actual, e `identity_links` explica por qué está unida cada pareja.

## 8. Lo que usa el negocio (`dim_person`, `fct_sales`, `rpt_identity_impact`)

- `dim_person` es la ficha de cada persona: cada dato sale de la fuente más fiable que lo tenga bien, y dice de cuál salió.
- `fct_sales` cuelga cada venta de su persona. Un test comprueba que suma lo mismo que los ficheros, al céntimo.
- `rpt_identity_impact` resume cuánto cambia el negocio al unir cuentas: cuántas personas tenían varias cuentas y qué parte de los ingresos suman.

## 9. Medir y comprobar (`models/eval`, `metric_figures`, `scripts/`)

- `models/eval` compara las personas del proyecto con la verdad del generador, en pares de cuentas: cuántas uniones son correctas (precisión) y cuántas de las reales se encuentran (cobertura), en total y por escenario, y lista las uniones falsas.
- `metric_figures` reúne las cifras de cada foto y un test las compara con las esperadas: si una no cuadra, el build falla.
- `make stability` construye las dos fotos y comprueba que cada cuenta que cambia de identificador lo hace por una causa conocida.
- `scripts/write_results.py` escribe [results.md](results.md) desde la base de datos, sin cifras tecleadas a mano.

## Órdenes

| Orden | Qué hace |
|---|---|
| `make setup` | Crea el entorno con las versiones fijadas |
| `make data` | Genera los datos sintéticos |
| `make test-gen` | Comprueba el generador |
| `make build SNAPSHOT=<fecha>` | Construye y prueba una foto (sin fecha, la última) |
| `make stability` | Construye las dos fotos y compara los identificadores |
| `make results` | Escribe `docs/results.md` y las cifras de los README |
| `make all` | Datos y sus tests, las dos fotos, estabilidad y resultados, de principio a fin |
| `make clean` | Borra el entorno y lo construido |
