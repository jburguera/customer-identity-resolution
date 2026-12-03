# Resultados

> Página generada por `scripts/write_results.py` a partir de la base de datos local (`make all`). No se edita a mano. Todos los datos son sintéticos.

## Acierto contra la verdad de fondo

Se cuenta en pares de cuentas: un par es real si las dos cuentas son de la misma persona según el generador, y unido si el proyecto les da el mismo identificador.

| Cifra | Foto 1 (2026-05-31) | Foto 2 (2026-06-07) |
|---|---|---|
| Personas reales | 2490 | 2640 |
| Pares reales (misma persona de verdad) | 1110 | 1190 |
| Pares unidos por el proyecto | 1055 | 1180 |
| Aciertos | 1050 | 1180 |
| Uniones falsas | 5 | 0 |
| Pares reales no encontrados | 60 | 10 |
| Precisión (de lo unido, cuánto es correcto) | 99,53 % | 100,00 % |
| Cobertura (de lo real, cuánto se encuentra) | 94,59 % | 99,16 % |

## Pares por escenario

| Escenario | F1 reales | F1 encontrados | F2 reales | F2 encontrados |
|---|---|---|---|---|
| S0 | 0 | 0 | 60 | 60 |
| S1 | 400 | 400 | 400 | 400 |
| S2 | 200 | 200 | 200 | 200 |
| S3 | 150 | 150 | 150 | 150 |
| S4 | 120 | 120 | 120 | 120 |
| S5 | 180 | 180 | 180 | 180 |
| S8 | 50 | 0 | 50 | 40 |
| S11 | 10 | 0 | 30 | 30 |

## Estabilidad del identificador de 2026-05-31 a 2026-06-07

| Cifra | Valor |
|---|---|
| Cuentas de persona de la primera foto | 3540 |
| Cuentas con el identificador cambiado | 55 |
| · por una decisión `merge` | 40 |
| · por una cuenta nueva que une dos grupos | 10 |
| · por una decisión `keep_apart` | 5 |
| · sin explicar | 0 |
| Identificadores emitidos en la primera foto | 2545 |
| · que resuelven a uno vigente | 2545 |
| Cuentas cuyo identificador habría cambiado si saliera del correo | 80 |

## Qué cambia en el negocio al unir cuentas

| Cifra | Foto 1 (2026-05-31) | Foto 2 (2026-06-07) |
|---|---|---|
| Personas | 2545 | 2650 |
| Personas con 2 o más cuentas | 935 | 1040 |
| Parte de los ingresos de esas personas | 54,79 % | 57,38 % |
| Del top 100 por ingresos, con las ventas repartidas en varias cuentas | 69 | 70 |

## Todas las cifras comprobadas

Cada cifra real se compara con la esperada en cada build; si una no cuadra, el build falla.

| Cifra | F1 esperado | F1 obtenido | F2 esperado | F2 obtenido | Cuadra |
|---|---|---|---|---|---|
| raw_accounts_total | 3615 | 3615 | 3835 | 3835 | sí |
| person_accounts | 3540 | 3540 | 3760 | 3760 | sí |
| organizations | 60 | 60 | 60 | 60 | sí |
| excluded_accounts | 15 | 15 | 15 | 15 | sí |
| invalid_documents | 40 | 40 | 40 | 40 | sí |
| placeholder_values | 3 | 3 | 3 | 3 | sí |
| placeholder_accounts_email | 30 | 30 | 30 | 30 | sí |
| placeholder_accounts_doc | 25 | 25 | 25 | 25 | sí |
| placeholder_accounts_phone | 12 | 12 | 12 | 12 | sí |
| accounts_with_email_history | 0 | 0 | 80 | 80 | sí |
| pairs_auto_total | 995 | 995 | 1075 | 1075 | sí |
| pairs_auto_r1_doc | 210 | 210 | 240 | 240 | sí |
| pairs_auto_r2_email | 665 | 665 | 695 | 695 | sí |
| pairs_auto_r3_phone | 120 | 120 | 140 | 140 | sí |
| decisions_total | 0 | 0 | 120 | 120 | sí |
| decisions_keep_apart | 0 | 0 | 80 | 80 | sí |
| decisions_merge | 0 | 0 | 40 | 40 | sí |
| review_queue_pending | 145 | 145 | 30 | 30 | sí |
| review_queue_w1_shared_email | 40 | 40 | 10 | 10 | sí |
| review_queue_w2_shared_phone | 20 | 20 | 5 | 5 | sí |
| review_queue_w3_same_name_postal | 80 | 80 | 10 | 10 | sí |
| review_queue_w4_shared_doc | 0 | 0 | 0 | 0 | sí |
| review_queue_doc_conflict | 5 | 5 | 5 | 5 | sí |
| effective_links | 995 | 995 | 1110 | 1110 | sí |
| persons_resolved | 2545 | 2545 | 2650 | 2650 | sí |
| persons_multi_account | 935 | 935 | 1040 | 1040 | sí |
| max_accounts_per_person | 3 | 3 | 3 | 3 | sí |
| sales_total | 16000 | 16000 | 16550 | 16550 | sí |
| sales_webshop | 9000 | 9000 | 9300 | 9300 | sí |
| sales_pos | 7000 | 7000 | 7250 | 7250 | sí |
| sales_without_person | 1530 | 1530 | 1580 | 1580 | sí |
| true_persons | 2490 | 2490 | 2640 | 2640 | sí |
| eval_true_pairs | 1110 | 1110 | 1190 | 1190 | sí |
| eval_predicted_pairs | 1055 | 1055 | 1180 | 1180 | sí |
| eval_tp | 1050 | 1050 | 1180 | 1180 | sí |
| eval_fp | 5 | 5 | 0 | 0 | sí |
| eval_fn | 60 | 60 | 10 | 10 | sí |
