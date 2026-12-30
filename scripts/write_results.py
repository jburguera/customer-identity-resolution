"""Write docs/results.md and the results block of README.md and README.en.md.

Every figure comes from build/results.duckdb (filled by make stability): none is typed by hand.
The READMEs keep their own text; only the part between the results markers is rewritten.
"""

import re
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DB = ROOT / "build" / "results.duckdb"
START, END = "<!-- results:start -->", "<!-- results:end -->"

STABILITY_LABELS = {
    "accounts_compared": "Cuentas de persona de la primera foto",
    "accounts_id_changed": "Cuentas con el identificador cambiado",
    "changed_by_merge_decision": "De ellas, por una decisión `merge`",
    "changed_by_new_bridging_account": "De ellas, por una cuenta nueva que une dos grupos",
    "changed_by_keep_apart_decision": "De ellas, por una decisión `keep_apart`",
    "changed_unexplained": "De ellas, sin explicar",
    "old_ids": "Identificadores emitidos en la primera foto",
    "old_ids_resolving": "De ellos, los que llevan a uno vigente",
    "accounts_changed_if_id_from_email": "Cuentas cuyo identificador habría cambiado si saliera del correo",
}

# What each scenario of the generator puts to the test (only those with real pairs)
SCENARIO_LABELS = {
    "S0": "Una sola cuenta en la primera foto; en la segunda, 60 personas abren otra",
    "S1": "Mismo correo en la tienda online y en la física",
    "S2": "Mismo correo escrito de otra forma, tienda online y facturación",
    "S3": "Mismo documento, tienda física y facturación",
    "S4": "Mismo teléfono en otro formato, tienda online y física",
    "S5": "Cadena de tres cuentas: la 1 y la 2 comparten correo; la 2 y la 3, documento",
    "S8": "Solo coinciden nombre y código postal: necesitan que una persona decida",
    "S11": "Nada en común hasta que una tercera cuenta las conecta",
}


def pct(value, lang="es"):
    text = f"{value * 100:.2f} %"
    return text.replace(".", ",") if lang == "es" else text.replace(" %", "%")


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def load(con):
    f1, f2 = con.execute("select min(snapshot_date), max(snapshot_date) from figures").fetchone()
    if f1 == f2:
        sys.exit("results.duckdb holds one snapshot only: run make stability first")

    def by_snapshot(sql):
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        return {r[0]: dict(zip(cols, r)) for r in cur.fetchall()}

    return {
        "f1": f1,
        "f2": f2,
        "eval": by_snapshot("select * from eval_pair_metrics"),
        "impact": by_snapshot("select * from identity_impact"),
        "figures": con.execute(
            """
            select metric,
                max(expected) filter (where snapshot_date = ?) as e1,
                max(actual) filter (where snapshot_date = ?) as a1,
                max(expected) filter (where snapshot_date = ?) as e2,
                max(actual) filter (where snapshot_date = ?) as a2
            from figures group by metric order by min(rowid)
            """,
            [f1, f1, f2, f2],
        ).fetchall(),
        "scenarios": con.execute(
            """
            select scenario,
                coalesce(max(true_pairs) filter (where snapshot_date = ?), 0),
                coalesce(max(found_pairs) filter (where snapshot_date = ?), 0),
                coalesce(max(true_pairs) filter (where snapshot_date = ?), 0),
                coalesce(max(found_pairs) filter (where snapshot_date = ?), 0)
            from eval_by_scenario group by scenario
            order by try_cast(regexp_extract(scenario, '\\d+') as int), scenario
            """,
            [f1, f1, f2, f2],
        ).fetchall(),
        "stability": con.execute("select metric, value from stability order by position").fetchall(),
    }


def results_page(r):
    f1, f2, ev, im = r["f1"], r["f2"], r["eval"], r["impact"]
    a, b = ev[f1], ev[f2]
    accuracy = [
        ("Personas reales", a["true_persons"], b["true_persons"]),
        ("Pares reales (misma persona de verdad)", a["true_pairs"], b["true_pairs"]),
        ("Pares unidos por el proyecto", a["predicted_pairs"], b["predicted_pairs"]),
        ("Aciertos", a["tp"], b["tp"]),
        ("Uniones falsas", a["fp"], b["fp"]),
        ("Pares reales no encontrados", a["fn"], b["fn"]),
        ("Precisión (de lo unido, cuánto es correcto)", pct(a["pair_precision"]), pct(b["pair_precision"])),
        ("Cobertura (de lo real, cuánto se encuentra)", pct(a["pair_recall"]), pct(b["pair_recall"])),
    ]
    impact = [
        ("Personas", im[f1]["persons_total"], im[f2]["persons_total"]),
        ("Personas con 2 o más cuentas", im[f1]["persons_multi_account"], im[f2]["persons_multi_account"]),
        ("Parte de los ingresos de esas personas", pct(im[f1]["revenue_multi_account_share"]),
         pct(im[f2]["revenue_multi_account_share"])),
        ("Del top 100 por ingresos, con las ventas repartidas en varias cuentas",
         im[f1]["top100_with_split_sales"], im[f2]["top100_with_split_sales"]),
    ]
    figures = [
        (m, e1, a1, e2, a2, "sí" if (e1, e2) == (a1, a2) else "**no**")
        for m, e1, a1, e2, a2 in r["figures"]
    ]
    head = ["Cifra", f"Foto 1 ({f1})", f"Foto 2 ({f2})"]
    return "\n\n".join([
        "# Resultados",
        "> Página generada por `scripts/write_results.py` a partir de la base de datos local "
        "(`make all`). No se edita a mano. Todos los datos son sintéticos.",
        "## Acierto contra la verdad de fondo\n\n"
        "Se cuenta en pares de cuentas: un par es real si las dos cuentas son de la misma persona "
        "según el generador, y unido si el proyecto les da el mismo identificador.\n\n"
        + table(head, accuracy),
        "## Pares por escenario\n\n"
        + table(["Escenario", "Qué pasa", "Foto 1: reales", "Foto 1: encontrados",
                 "Foto 2: reales", "Foto 2: encontrados"],
                [(s, SCENARIO_LABELS[s], *n) for s, *n in r["scenarios"]])
        + "\n\nLos demás escenarios son trampas: personas distintas que comparten correo (S6), teléfono (S6b), "
          "nombre y código postal (S7) o nombre y correo (S12 y S13). No tienen pares reales, así que no salen "
          "en la tabla. Las uniones falsas de la foto 1 son las de S12.",
        f"## Estabilidad del identificador de {f1} a {f2}\n\n"
        + table(["Cifra", "Valor"], [(STABILITY_LABELS[m], v) for m, v in r["stability"]]),
        "## Qué cambia en el negocio al unir cuentas\n\n" + table(head, impact),
        "## Todas las cifras comprobadas\n\n"
        "Cada cifra real se compara con la esperada en cada build; si una no cuadra, el build falla.\n\n"
        + table(["Cifra", "Foto 1: esperado", "Foto 1: obtenido", "Foto 2: esperado", "Foto 2: obtenido", "Cuadra"], figures),
    ]) + "\n"


def readme_block(r, lang):
    f1, f2, ev, im = r["f1"], r["f2"], r["eval"], r["impact"]
    a, b = ev[f1], ev[f2]
    stab = dict(r["stability"])
    if lang == "es":
        rows = [
            ("Precisión (pares)", pct(a["pair_precision"]), pct(b["pair_precision"])),
            ("Cobertura (pares)", pct(a["pair_recall"]), pct(b["pair_recall"])),
            ("Uniones falsas", a["fp"], b["fp"]),
            ("Personas con 2 o más cuentas", im[f1]["persons_multi_account"], im[f2]["persons_multi_account"]),
            ("Parte de los ingresos de esas personas", pct(im[f1]["revenue_multi_account_share"]),
             pct(im[f2]["revenue_multi_account_share"])),
        ]
        head = ["Cifra", f"Foto 1 ({f1})", f"Foto 2 ({f2})"]
        tail = (f"De una foto a otra cambian de identificador {stab['accounts_id_changed']} de "
                f"{stab['accounts_compared']} cuentas, todas por una causa conocida "
                f"({stab['changed_unexplained']} sin explicar). Si el identificador saliera del correo, "
                f"habrían cambiado {stab['accounts_changed_if_id_from_email']}.\n\n"
                "Detalle completo en [docs/results.md](docs/results.md).")
    else:
        rows = [
            ("Precision (pairs)", pct(a["pair_precision"], "en"), pct(b["pair_precision"], "en")),
            ("Recall (pairs)", pct(a["pair_recall"], "en"), pct(b["pair_recall"], "en")),
            ("False merges", a["fp"], b["fp"]),
            ("People with 2 or more accounts", im[f1]["persons_multi_account"], im[f2]["persons_multi_account"]),
            ("Share of revenue from those people", pct(im[f1]["revenue_multi_account_share"], "en"),
             pct(im[f2]["revenue_multi_account_share"], "en")),
        ]
        head = ["Figure", f"Snapshot 1 ({f1})", f"Snapshot 2 ({f2})"]
        tail = (f"Between snapshots, {stab['accounts_id_changed']} of {stab['accounts_compared']} accounts "
                f"change id, all for a known reason ({stab['changed_unexplained']} unexplained). "
                f"Had the id been derived from the email, {stab['accounts_changed_if_id_from_email']} "
                "would have changed.\n\nFull detail (in Spanish) in [docs/results.md](docs/results.md).")
    return f"{START}\n{table(head, rows)}\n\n{tail}\n{END}"


def replace_block(path, block):
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        sys.exit(f"{path.name} has no results markers")
    path.write_text(pattern.sub(lambda _: block, text), encoding="utf-8")


def main():
    con = duckdb.connect(str(RESULTS_DB), read_only=True)
    r = load(con)
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "results.md").write_text(results_page(r), encoding="utf-8")
    replace_block(ROOT / "README.md", readme_block(r, "es"))
    replace_block(ROOT / "README.en.md", readme_block(r, "en"))
    print("Wrote docs/results.md and the results block of README.md and README.en.md")


if __name__ == "__main__":
    main()
