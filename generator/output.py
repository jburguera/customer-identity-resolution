"""Writes the snapshots, the ground truth and the sha256 manifest."""

import csv
import hashlib
import shutil
from datetime import datetime
from pathlib import Path

from .world import F1_DATE, F2_DATE, World

COLUMNS = {
    "webshop_accounts": ["account_id", "email", "first_name", "last_name", "phone",
                         "postal_code", "created_at", "updated_at"],
    "pos_customers": ["customer_id", "full_name", "phone", "email", "postal_code", "doc_id",
                      "created_at"],
    "erp_contacts": ["contact_id", "contact_type", "legal_name", "doc_id", "email", "phone",
                     "postal_code", "created_at"],
    "webshop_orders": ["order_id", "account_id", "ordered_at", "total_eur", "status"],
    "pos_tickets": ["ticket_id", "customer_id", "store_code", "sold_at", "total_eur", "kind"],
    "merge_decisions": ["a_source", "a_account_id", "b_source", "b_account_id", "decision",
                        "decided_by", "decided_at", "note"],
}
TRUTH_COLUMNS = ["source_system", "account_id", "true_person_id", "scenario", "event"]
ACCOUNT_FILES = {"webshop": ("webshop_accounts", "account_id"),
                 "pos": ("pos_customers", "customer_id"),
                 "erp": ("erp_contacts", "contact_id")}


def write_csv(path: Path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: fmt(row.get(c, "")) for c in columns})


def fmt(value):
    return value.strftime("%Y-%m-%d %H:%M:%S") if isinstance(value, datetime) else value


def write_all(world: World, out: Path):
    for sub in ("raw", "truth"):
        shutil.rmtree(out / sub, ignore_errors=True)  # never leave stale files behind
    snapshots = {
        F1_DATE: (world.f1_accounts, lambda a: world.f1_rows[id(a)], False, []),
        F2_DATE: (world.f2_accounts, lambda a: a.fields, True, world.decisions),
    }
    for date, (accounts, fields_of, in_f2, decisions) in snapshots.items():
        raw = out / "raw" / date
        for system, (name, id_col) in ACCOUNT_FILES.items():
            rows = [{id_col: a.account_id, **fields_of(a)} for a in accounts if a.system == system]
            rows.sort(key=lambda r: int(r[id_col].lstrip("C")))
            write_csv(raw / f"{name}.csv", COLUMNS[name], rows)
        write_csv(raw / "webshop_orders.csv", COLUMNS["webshop_orders"], world.orders[date])
        write_csv(raw / "pos_tickets.csv", COLUMNS["pos_tickets"], world.tickets[date])
        write_csv(raw / "merge_decisions.csv", COLUMNS["merge_decisions"], decisions)

        truth = [{
            "source_system": a.system,
            "account_id": a.account_id,
            "true_person_id": a.person.pid if a.person else "",
            "scenario": a.scenario,
            "event": a.event if in_f2 else "",
        } for a in accounts]
        truth.sort(key=lambda r: (r["source_system"], int(r["account_id"].lstrip("C"))))
        write_csv(out / "truth" / date / "account_truth.csv", TRUTH_COLUMNS, truth)

    write_manifest(out)


def write_manifest(out: Path):
    lines = []
    for path in sorted(p for p in out.rglob("*.csv")):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.relative_to(out).as_posix()}\n")
    (out / "MANIFEST.sha256").write_text("".join(lines), encoding="utf-8")
