import csv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
F1, F2 = "2026-05-31", "2026-06-07"
SNAPSHOTS = (F1, F2)
ID_COLUMN = {"webshop": "account_id", "pos": "customer_id", "erp": "contact_id"}
ACCOUNT_FILE = {"webshop": "webshop_accounts", "pos": "pos_customers", "erp": "erp_contacts"}


def read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def raw(snapshot, name):
    return read_csv(DATA / "raw" / snapshot / f"{name}.csv")


def truth(snapshot):
    return read_csv(DATA / "truth" / snapshot / "account_truth.csv")


@pytest.fixture(scope="session")
def accounts():
    """{snapshot: {(system, id): row + truth columns}}, every account of every system."""
    if not (DATA / "MANIFEST.sha256").exists():
        pytest.fail("data/ is missing: run `make data` first")
    result = {}
    for snap in SNAPSHOTS:
        by_key = {(t["source_system"], t["account_id"]): dict(t) for t in truth(snap)}
        for system, name in ACCOUNT_FILE.items():
            for row in raw(snap, name):
                key = (system, row[ID_COLUMN[system]])
                assert key in by_key, f"{key} has no truth row in {snap}"
                by_key[key].update(row)
        result[snap] = by_key
    return result


@pytest.fixture(scope="session")
def person_accounts(accounts):
    return {snap: {k: a for k, a in accs.items() if a["true_person_id"]}
            for snap, accs in accounts.items()}
