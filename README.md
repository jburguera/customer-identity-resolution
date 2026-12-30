# customer-identity-resolution

[English version](README.en.md)

> **Aviso:** todos los datos de este repositorio son sintéticos, generados por el propio proyecto con una semilla fija. No contiene datos de personas ni empresas reales. "Ciclos Ejemplo" es una empresa inventada.

**Qué hace:** reconoce qué cuentas de tres sistemas distintos son de la misma persona, las une en una sola ficha y mide cuánto acierta.

**Tecnologías:** Python, dbt, DuckDB, SQL, pytest y GitHub Actions.

**Qué demuestra:** modelado de datos por capas con dbt, resolución de identidades con reglas explicables, revisión humana de los casos dudosos, y más de 150 comprobaciones automáticas (dbt y pytest) en cada ejecución.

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
    raw["CSV por foto<br/>tienda online, tiendas, facturación"] --> stg["Lectura y<br/>normalización"]
    stg --> hist["Historial de valores<br/>y valores comodín"]
    hist --> pairs["Pares candidatos"]
    pairs --> rules{"Reglas"}
    rules -- "claro" --> auto["Unión automática"]
    rules -- "dudoso" --> queue["Cola de revisión"]
    queue --> dec["Decisiones de<br/>una persona"]
    dec --> links["Enlaces efectivos"]
    auto --> links
    links --> groups["Grupos de cuentas<br/>y person_id"]
    groups --> out["Ficha de persona, ventas,<br/>redirecciones, impacto"]
    groups --> eval["Evaluación contra<br/>la verdad de fondo"]
```

Una *foto* es una copia completa de los tres sistemas en una fecha. La explicación pieza a pieza está en [docs/como_funciona.md](docs/como_funciona.md) y el porqué de cada decisión en [docs/decisions.md](docs/decisions.md).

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

Cómo leerlo:

- **Precisión** es, de lo que se une, cuánto es correcto. **Cobertura** es, de lo que habría que unir, cuánto se encuentra.
- En la primera foto faltan 60 pares: 50 solo comparten nombre y código postal, así que van a revisión, y 10 no tienen todavía nada en común. Las 5 uniones falsas son padres e hijos con el mismo nombre y correo.
- La segunda foto mejora porque ya incluye 120 decisiones de revisión, **que en estos datos siempre son correctas**. Con personas reales no se debe esperar un 100 %.

## Los tres proyectos

Forman una serie sobre la misma empresa inventada, Ciclos Ejemplo. Cada uno trae sus propios datos sintéticos y funciona solo, sin necesitar a los otros.

| | Proyecto | Qué hace |
|---|---|---|
| 1 | **customer-identity-resolution** (este proyecto) | Une las cuentas repetidas y crea una ficha por persona |
| 2 | [warehouse-writeback](https://github.com/jburguera/warehouse-writeback) | Devuelve los datos corregidos a los sistemas de origen |
| 3 | [customer-360-page](https://github.com/jburguera/customer-360-page) | Enseña la ficha de cada cliente, si los datos de la noche son fiables |

## Límites

- **Lo que no comparte ningún dato no se une solo.** Dos cuentas de la misma persona con solo el nombre y el código postal en común van a la cola, no se unen.
- **Padre e hijo con el mismo nombre y el mismo correo** se unen por error si no hay documentos que los distingan. Lo corrige una decisión `keep_apart`.
- **Deshacer una unión** deja el identificador antiguo con la cuenta más antigua; quien lo tuviera guardado para la otra cuenta debe volver a buscar por cuenta.
- **Si desaparece la cuenta más antigua** de una persona, su identificador cambia.
- **Nombres:** la regla de compatibilidad está pensada para nombres con nombre de pila y apellidos.
- **Escala:** se reconstruye todo en cada ejecución. Sirve para estos volúmenes, no para millones de cuentas sin rediseñarlo.
- **Datos sintéticos:** los errores de los datos reales son más variados que los que simula el generador.
