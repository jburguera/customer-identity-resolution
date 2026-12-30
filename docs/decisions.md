# Decisiones

Por qué el proyecto está hecho así, y qué no resuelve.

## Un identificador calculado, no un registro guardado

`person_id` se calcula en cada ejecución: es `P-` más los 12 primeros caracteres del sha256 de la clave de la cuenta ancla, la de `created_at` más antiguo del grupo (si empatan, la menor por sistema e identificador).

La otra opción era una tabla que guarda los identificadores ya emitidos y se actualiza en cada ejecución. Se descartó por tres motivos:

- **Se reconstruye desde cero.** Con los mismos ficheros sale siempre el mismo identificador, en cualquier máquina y sin depender de ejecuciones anteriores. No hay estado que se pueda corromper ni que haya que migrar.
- **Se puede probar.** El identificador es una función de los datos, así que un test puede comprobarlo y la estabilidad se mide comparando dos fotos.
- **No depende del correo ni del teléfono.** Solo de cuál es la cuenta ancla, que no cambia porque alguien cambie de correo.

Como cualquier identificador emitido es el de alguna cuenta estando sola, `person_id_redirect` permite resolver siempre uno antiguo al vigente: se busca la cuenta que lo originó y se mira a qué persona pertenece hoy.

El identificador sí cambia, a propósito, cuando cambia el grupo:

- una decisión `merge` une dos personas, y la que no tenía la cuenta más antigua toma el identificador de la otra;
- una cuenta nueva hace de puente entre dos grupos y pasa lo mismo;
- una decisión `keep_apart` separa una unión, y la cuenta que se va estrena el suyo.

`make stability` comprueba que todo cambio entre dos fotos tiene una de esas causas y falla si no.

## Un historial de valores

De cada cuenta se guardan todos los correos, teléfonos y documentos (ya normalizados) que han aparecido en cualquier foto hasta la actual, con la primera y la última foto en que se vieron. Las reglas comparan con todos ellos.

Motivo: si una persona cambia el correo en la tienda online y en la tienda física conserva el antiguo, comparar solo los valores actuales separaría lo que ya estaba unido. Con el historial la unión se mantiene y el identificador no cambia.

## Una cola de revisión en vez de unir lo dudoso

Las reglas solo unen solas cuando hay un dato fuerte compartido (documento, correo o teléfono), los nombres son compatibles y no hay documentos que se contradigan. Todo lo demás que se parece va a `review_queue` con el motivo y los datos de las dos cuentas a la vista:

- `W1_shared_email`, `W2_shared_phone`, `W4_shared_doc`: comparten un dato pero los nombres no encajan (una pareja que usa el mismo correo, un teléfono familiar).
- `W3_same_name_postal`: mismo nombre completo y mismo código postal, sin ningún dato de contacto en común. Puede ser la misma persona o dos vecinas que se llaman igual.
- `doc_conflict`: todo encaja salvo que cada cuenta tiene un documento válido distinto.

Una unión falsa es más cara que una que falta: mezcla compras, datos de contacto y consentimientos de dos personas. Por eso, ante la duda, decide una persona, y su decisión queda registrada en `merge_decisions.csv` con quién, cuándo y por qué. La decisión más reciente de cada par es la que manda.

## Valores comodín

Un correo como `sinemail@tienda.example` o un documento `00000000T` no identifican a nadie. Se descartan de dos formas: por una lista (`placeholder_values`) y por frecuencia, si un valor lo usan más de 3 cuentas y al menos dos de ellas tienen nombres incompatibles. La segunda caza los que nadie ha apuntado todavía, como un teléfono inventado que el personal teclea cuando el cliente no da el suyo.

## Las reglas son datos donde se puede

Qué dominios ignoran los puntos del correo (`email_provider_rules`), qué valores son comodín y qué cuentas son de prueba (`excluded_accounts`) están en ficheros de configuración, no en el código. Cambiarlos no exige tocar SQL.

## Límites

- **Deshacer una unión no devuelve el identificador antiguo a la otra cuenta.** El identificador se queda con la cuenta ancla; quien lo tuviera guardado para la otra cuenta debe volver a buscar por cuenta.
- **Si la cuenta ancla desaparece** de los sistemas, el grupo elige otra ancla y el identificador cambia; el antiguo ya no se puede resolver.
- **Unir por un dato compartido puede fallar** cuando dos personas comparten correo y nombre (padre e hijo con el mismo nombre). Sin documento que los distinga, se unen y hace falta una decisión `keep_apart`.
- **Un `keep_apart` puede no bastar** si las dos cuentas siguen unidas a través de una tercera. Un test lo detecta y para el build, pero hay que separar también ese otro enlace.
- **Lo que solo comparte nombre y código postal nunca se une solo**: depende de que alguien revise la cola.
- **La compatibilidad de nombres** compara palabra a palabra con un umbral de parecido. Está pensada para nombre de pila y apellidos; otros formatos de nombre necesitarían otra regla.
- **Todo se reconstruye en cada ejecución.** Para estos volúmenes tarda segundos; con millones de cuentas habría que limitar los pares candidatos y construir por partes.
- **Los datos son sintéticos.** El acierto medido vale para los casos que simula el generador; los datos reales tienen errores más variados.
