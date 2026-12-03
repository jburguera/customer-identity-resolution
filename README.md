# customer-identity-resolution

[English version](README.en.md)

> **Aviso:** todos los datos de este repositorio son sintéticos, generados por el propio proyecto con una semilla fija. No contiene datos de personas ni empresas reales. "Ciclos Ejemplo" es una empresa inventada.

## El problema

Ciclos Ejemplo vende bicicletas por tres vías: una tienda online, tiendas físicas con taller y un programa de facturación. Cada sistema guarda a sus clientes por su cuenta, así que la misma persona aparece varias veces: con otro correo, con el teléfono escrito de otra forma o con el nombre a medias. Sin unir esas cuentas, el negocio cuenta más clientes de los que tiene y no sabe quién compra de verdad.

Este proyecto une las cuentas de una misma persona con dbt y DuckDB, en un portátil y sin nube:

1. **Reglas que se pueden explicar.** Dos cuentas se unen solas si comparten documento, correo o teléfono y sus nombres son compatibles. Cada unión guarda el motivo y el valor compartido.
2. **Un identificador que no cambia con el correo.** Cada persona recibe un `person_id` que sale de su cuenta más antigua, no de sus datos de contacto.
3. **Lo dudoso lo decide una persona.** Los casos ambiguos (un correo compartido por dos nombres distintos, dos personas con el mismo nombre…) van a una cola de revisión.
4. **Las decisiones se registran.** Una unión equivocada se deshace con una decisión `keep_apart`; una que las reglas no ven se hace con `merge`.
5. **Se mide el acierto.** Como los datos son sintéticos, se conoce la verdad y se calcula cuánto acierta cada foto.

## Cómo funciona

```mermaid
flowchart LR
    raw["CSV por foto<br/>tienda online · tiendas · facturación"] --> stg["Lectura y<br/>normalización"]
    stg --> hist["Historial de valores<br/>y valores comodín"]
    hist --> pairs["Pares candidatos"]
    pairs --> rules{"Reglas"}
    rules -- "claro" --> auto["Unión automática"]
    rules -- "dudoso" --> queue["Cola de revisión"]
    queue --> dec["Decisiones de<br/>una persona"]
    dec --> links["Enlaces efectivos"]
    auto --> links
    links --> groups["Grupos de cuentas<br/>y person_id"]
    groups --> out["Ficha de persona · ventas<br/>redirecciones · impacto"]
    groups --> eval["Evaluación contra<br/>la verdad de fondo"]
```

La explicación pieza a pieza está en [docs/como_funciona.md](docs/como_funciona.md) y el porqué de cada decisión en [docs/decisions.md](docs/decisions.md).

## Cómo ejecutarlo

Hace falta Python 3.11 o superior y `make`.

```bash
make setup                      # crea el entorno virtual con las versiones fijadas
make all                        # datos, las dos fotos, estabilidad y docs/results.md
make build SNAPSHOT=2026-05-31  # (opcional) reconstruye una foto para explorarla
```

El resultado queda en `build/ciclos.duckdb`, una base de datos en un solo fichero que se puede consultar con DuckDB.

## Resultados

Hay dos fotos de los sistemas, con una semana de diferencia. Entre ellas hay clientes nuevos, cambios de correo y decisiones de la persona revisora. Estas cifras las escribe `make all`:

<!-- results:start -->
| Cifra | Foto 1 (2026-05-31) | Foto 2 (2026-06-07) |
|---|---|---|
| Precisión (pares) | 99,53 % | 100,00 % |
| Cobertura (pares) | 94,59 % | 99,16 % |
| Uniones falsas | 5 | 0 |
| Personas con 2 o más cuentas | 935 | 1040 |
| Parte de los ingresos de esas personas | 54,79 % | 57,38 % |

De una foto a otra cambian de identificador 55 de 3540 cuentas, todas por una causa conocida (0 sin explicar). Si el identificador saliera del correo, habrían cambiado 80.

Detalle completo en [docs/results.md](docs/results.md).
<!-- results:end -->

## Límites

- **Lo que no comparte ningún dato no se une solo.** Dos cuentas de la misma persona con solo el nombre y el código postal en común van a la cola, no se unen.
- **Padre e hijo con el mismo nombre y el mismo correo** se unen por error si no hay documentos que los distingan. Lo corrige una decisión `keep_apart`.
- **Deshacer una unión** deja el identificador antiguo con la cuenta más antigua; quien lo tuviera guardado para la otra cuenta debe volver a buscar por cuenta.
- **Si desaparece la cuenta más antigua** de una persona, su identificador cambia.
- **Nombres:** la regla de compatibilidad está pensada para nombres con nombre de pila y apellidos.
- **Escala:** se reconstruye todo en cada ejecución. Sirve para estos volúmenes, no para millones de cuentas sin rediseñarlo.
- **Datos sintéticos:** los errores de los datos reales son más variados que los que simula el generador.
