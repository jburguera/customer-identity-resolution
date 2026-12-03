"""Reviewer decisions (SPEC 5.5) and sales (SPEC 5.6)."""

from collections import Counter
from decimal import Decimal

import pytest

from conftest import F1, F2, SNAPSHOTS, raw


def test_decisions(accounts):
    assert raw(F1, "merge_decisions") == []
    rows = raw(F2, "merge_decisions")
    got = Counter()
    for d in rows:
        a = accounts[F2][(d["a_source"], d["a_account_id"])]
        b = accounts[F2][(d["b_source"], d["b_account_id"])]
        assert a["scenario"] == b["scenario"]
        same_person = a["true_person_id"] == b["true_person_id"]
        assert same_person == (d["decision"] == "merge")  # the reviewer is always right
        assert "2026-06-01" <= d["decided_at"] <= "2026-06-07 23:59:59" and d["decided_by"] and d["note"]
        got[(a["scenario"], d["decision"])] += 1
    assert got == {("S6", "keep_apart"): 30, ("S6b", "keep_apart"): 15, ("S7", "keep_apart"): 30,
                   ("S12", "keep_apart"): 5, ("S8", "merge"): 40}
    assert len({frozenset([(d["a_source"], d["a_account_id"]), (d["b_source"], d["b_account_id"])])
                for d in rows}) == 120


def money_ok(value, kinds):
    ranges = {"bike": (300, 3000), "accessory": (5, 150), "repair": (20, 250)}
    amount = Decimal(value)
    return amount == amount.quantize(Decimal("0.01")) and any(
        Decimal(lo) <= amount <= Decimal(hi) for lo, hi in (ranges[k] for k in kinds))


@pytest.mark.parametrize("snap", SNAPSHOTS)
def test_orders(accounts, snap):
    orders = raw(snap, "webshop_orders")
    scen = {k[1]: a["scenario"] for k, a in accounts[snap].items() if k[0] == "webshop"}
    assert [o["order_id"] for o in orders] == [str(n) for n in range(1, len(orders) + 1)]
    assert sum(scen[o["account_id"]] == "TEST" for o in orders) == 30
    assert sum(o["status"] == "refunded" for o in orders) == round(len(orders) * 0.03)
    assert {o["status"] for o in orders} == {"completed", "refunded"}
    for o in orders:
        assert "2024-01-01" <= o["ordered_at"] <= f"{snap} 23:59:59"
        assert money_ok(o["total_eur"], ("bike", "accessory")), o


@pytest.mark.parametrize("snap", SNAPSHOTS)
def test_tickets(accounts, snap):
    tickets = raw(snap, "pos_tickets")
    pos_ids = {k[1] for k, a in accounts[snap].items() if k[0] == "pos"}
    assert sum(t["customer_id"] == "" for t in tickets) == (1500 if snap == F1 else 1550)
    assert all(t["customer_id"] in pos_ids for t in tickets if t["customer_id"])
    for t in tickets:
        assert t["kind"] in ("sale", "repair")
        kinds = ("repair",) if t["kind"] == "repair" else ("bike", "accessory")
        assert money_ok(t["total_eur"], kinds), t
        assert "2024-01-01" <= t["sold_at"] <= f"{snap} 23:59:59"


@pytest.mark.parametrize("name,id_col", [("webshop_orders", "order_id"), ("pos_tickets", "ticket_id")])
def test_snapshot2_sales_extend_snapshot1(accounts, name, id_col):
    old, new = raw(F1, name), raw(F2, name)
    assert new[:len(old)] == old
    for row in new[len(old):]:
        assert row[next(c for c in row if c.endswith("_at"))] >= "2026-06-01"
    if name == "webshop_orders":
        test_ids = {k[1] for k, a in accounts[F2].items() if a["scenario"] == "TEST"}
        assert not any(r["account_id"] in test_ids for r in new[len(old):])


def test_no_sales_before_account_exists(accounts):
    created = {k: a["created_at"] for k, a in accounts[F2].items()}
    for o in raw(F2, "webshop_orders"):
        assert o["ordered_at"] >= created[("webshop", o["account_id"])]
    for t in raw(F2, "pos_tickets"):
        if t["customer_id"]:
            assert t["sold_at"] >= created[("pos", t["customer_id"])]
