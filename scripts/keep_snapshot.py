"""Keep what later steps need from the snapshot just built.

dbt rebuilds build/ciclos.duckdb for one snapshot at a time, so building F2 overwrites F1.
This copies the few tables that the stability check and docs/results.md need into
build/results.duckdb, tagged with their snapshot.

Usage: python scripts/keep_snapshot.py 2026-05-31
"""

import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
BUILD_DB = ROOT / "build" / "ciclos.duckdb"
RESULTS_DB = ROOT / "build" / "results.duckdb"

# kept table -> query on the dbt database (attached as src)
KEPT = {
    "accounts": """
        select b.account_key, b.person_id, a.email_norm, a.created_at
        from src.main.bridge_account_person as b
        inner join src.main.int_accounts as a using (account_key)
    """,
    "redirects": "select issued_person_id, current_person_id from src.main.person_id_redirect",
    "decisions": "select account_key_a, account_key_b, decision from src.main.stg_merge_decisions",
    "figures": """
        select m.metric, e.expected, m.value as actual
        from src.main.metric_figures as m
        left join src.main.expected_figures as e
            on e.metric = m.metric and e.snapshot_date = m.snapshot_date
    """,
    "eval_pair_metrics": "select * exclude (snapshot_date) from src.main.eval_pair_metrics",
    "eval_by_scenario": "select * exclude (snapshot_date) from src.main.eval_by_scenario",
    "identity_impact": "select * from src.main.rpt_identity_impact",
}


def main(snapshot: str) -> None:
    con = duckdb.connect(str(RESULTS_DB))
    con.execute(f"attach '{BUILD_DB}' as src (read_only)")
    built = con.execute("select distinct snapshot_date from src.main.metric_figures").fetchall()
    if [str(row[0]) for row in built] != [snapshot]:
        sys.exit(f"build/ciclos.duckdb holds {built}, not {snapshot}: build it first")

    for table, query in KEPT.items():
        select = f"select date '{snapshot}' as snapshot_date, * from ({query})"
        con.execute(f"create table if not exists {table} as {select} limit 0")
        con.execute(f"delete from {table} where snapshot_date = date '{snapshot}'")
        con.execute(f"insert into {table} {select}")
    print(f"Kept {len(KEPT)} tables of {snapshot} in {RESULTS_DB.relative_to(ROOT)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
