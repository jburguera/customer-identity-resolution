"""Exact counts from SPEC 5.2 to 5.6, per file and per scenario."""

from collections import Counter, defaultdict

import pytest

from conftest import DATA, F1, F2, SNAPSHOTS, raw

ROWS = {
    "webshop_accounts": (1450, 1540),
    "pos_customers": (1350, 1450),
    "erp_contacts": (815, 845),
    "webshop_orders": (9000, 9300),
    "pos_tickets": (7000, 7250),
    "merge_decisions": (0, 120),
}

HEADERS = {
    "webshop_accounts": "account_id,email,first_name,last_name,phone,postal_code,created_at,updated_at",
    "pos_customers": "customer_id,full_name,phone,email,postal_code,doc_id,created_at",
    "erp_contacts": "contact_id,contact_type,legal_name,doc_id,email,phone,postal_code,created_at",
    "webshop_orders": "order_id,account_id,ordered_at,total_eur,status",
    "pos_tickets": "ticket_id,customer_id,store_code,sold_at,total_eur,kind",
    "merge_decisions": "a_source,a_account_id,b_source,b_account_id,decision,decided_by,decided_at,note",
}

# scenario: (persons, webshop accounts, pos accounts, erp accounts) in F1
F1_SCENARIOS = {
    "S0": (1300, 600, 450, 250), "S1": (400, 400, 400, 0), "S2": (200, 200, 0, 200),
    "S3": (150, 0, 150, 150), "S4": (120, 120, 120, 0), "S5": (60, 60, 60, 60),
    "S6": (80, 40, 40, 0), "S6b": (40, 0, 40, 0), "S7": (60, 0, 30, 30),
    "S8": (50, 0, 50, 50), "S11": (10, 10, 0, 10), "S12": (10, 5, 5, 0),
    "S13": (10, 0, 5, 5), "ORG": (0, 0, 0, 60), "TEST": (0, 15, 0, 0),
}
F2_SCENARIOS = {**F1_SCENARIOS, "S0": (1300, 620, 490, 250), "S11": (10, 10, 10, 10),
                "E2": (150, 70, 50, 30)}


@pytest.mark.parametrize("name", ROWS)
@pytest.mark.parametrize("i", [0, 1])
def test_rows_and_header_per_file(name, i):
    path = DATA / "raw" / SNAPSHOTS[i] / f"{name}.csv"
    assert path.read_text(encoding="utf-8").splitlines()[0] == HEADERS[name]
    assert len(raw(SNAPSHOTS[i], name)) == ROWS[name][i]


@pytest.mark.parametrize("snap,expected", [(F1, F1_SCENARIOS), (F2, F2_SCENARIOS)])
def test_persons_and_accounts_per_scenario(accounts, snap, expected):
    persons, per_system = defaultdict(set), Counter()
    for (system, _), a in accounts[snap].items():
        if a["true_person_id"]:
            persons[a["scenario"]].add(a["true_person_id"])
        per_system[(a["scenario"], system)] += 1
    got = {sc: (len(persons[sc]), per_system[(sc, "webshop")], per_system[(sc, "pos")],
                per_system[(sc, "erp")]) for sc in expected}
    assert got == expected
    assert sum(len(v) for v in persons.values()) == (2490 if snap == F1 else 2640)
    assert sum(1 for a in accounts[snap].values() if a["true_person_id"]) == (3540 if snap == F1 else 3760)


def test_ids_start_at_one_and_collide_between_systems(accounts):
    ids = {s: {k[1] for k in accounts[F1] if k[0] == s} for s in ("webshop", "pos")}
    assert "1" in ids["webshop"] and "1" in ids["pos"]
    assert {str(n) for n in range(1, 1451)} == ids["webshop"]


def test_snapshot2_events(accounts):
    events = Counter((a["event"], a["scenario"], k[0]) for k, a in accounts[F2].items() if a["event"])
    assert events == {("E1", "S0", "webshop"): 40, ("E1", "S1", "webshop"): 40,
                      ("E3", "S0", "pos"): 40, ("E3", "S0", "webshop"): 20,
                      ("E4", "S11", "pos"): 10}
    assert not any(a["event"] for a in accounts[F1].values())


def test_snapshot2_keeps_snapshot1_accounts(accounts):
    """F1 accounts are unchanged in F2, except the email and updated_at of E1 accounts."""
    for key, old in accounts[F1].items():
        new = dict(accounts[F2][key])
        if new["event"] == "E1":
            assert new["email"] != old["email"] and new["updated_at"] >= "2026-06-01"
            new["email"], new["updated_at"] = old["email"], old["updated_at"]
        new["event"] = old["event"]
        assert new == old, key


def test_special_cases(person_accounts, accounts):
    for snap in SNAPSHOTS:
        accs = person_accounts[snap]
        def count(system, col, value):
            return sum(1 for (s, _), a in accs.items() if s == system and a.get(col) == value)
        assert count("pos", "email", "sinemail@tienda.example") == 30
        assert count("erp", "doc_id", "00000000T") == 25
        phones = [a for (s, _), a in accs.items() if s == "pos"
                  and a["phone"].replace(" ", "").replace("-", "").endswith("099999999")]
        assert len(phones) == 12
        orgs = [a for a in accounts[snap].values() if a["scenario"] == "ORG"]
        assert len(orgs) == 60 and all(a["contact_type"] == "company" for a in orgs)
        assert all(a["contact_type"] == "person" for (s, _), a in accs.items() if s == "erp")
        org_emails = {a["email"] for a in orgs if a["email"]}
        assert sum(1 for (s, _), a in accs.items() if s == "webshop" and a["email"] in org_emails) == 10
        tests = [a for a in accounts[snap].values() if a["scenario"] == "TEST"]
        assert sorted(a["email"] for a in tests) == sorted(f"qa+{n}@tienda.example" for n in range(1, 16))
