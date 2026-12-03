"""Safety rules of SPEC 5.1 and "accounts share exactly what the scenario says" (5.3, 5.5)."""

import re
from collections import Counter, defaultdict
from itertools import combinations

import pytest

from conftest import F1, F2, SNAPSHOTS
from generator.rules import (
    ALLOWED_DOMAINS,
    CAPITAL_POSTAL_CODES,
    PLACEHOLDER_DOC,
    PLACEHOLDER_EMAIL,
    PLACEHOLDER_PHONE,
    is_valid_doc,
    normalize_doc,
    normalize_email,
    normalize_name,
    normalize_phone,
)

PHONE_FORMATS = (r"\d{9}", r"\d{3} \d{3} \d{3}", r"\d{3}-\d{3}-\d{3}", r"\+34 \d{3} \d{3} \d{3}", r"0034\d{9}")
PLACEHOLDERS = {("email", PLACEHOLDER_EMAIL), ("doc", PLACEHOLDER_DOC), ("phone", PLACEHOLDER_PHONE)}


def name_of(a):
    raw = a.get("legal_name") or a.get("full_name") or f"{a['first_name']} {a['last_name']}"
    return normalize_name(raw)


def values(a):
    """Normalised contact values of one account; documents only when valid."""
    out = set()
    if (e := normalize_email(a.get("email"))):
        out.add(("email", e))
    if (p := normalize_phone(a.get("phone"))):
        out.add(("phone", p))
    if (d := normalize_doc(a.get("doc_id"))) and is_valid_doc(d):
        out.add(("doc", d))
    return out


def test_normalisation_examples_from_spec():
    assert normalize_email("  Ana.Ruiz+bici@Correo-G.example ") == "anaruiz@correo-g.example"
    assert normalize_email("Ana.Ruiz@correo.example") == "ana.ruiz@correo.example"
    assert normalize_email("sin arroba") is None
    for raw in ("+34 012 345 678", "0034012345678", "012-345-678", "34012345678"):
        assert normalize_phone(raw) == "012345678"
    assert normalize_phone("12345678") is None
    assert normalize_doc(" 99.123.456-b ") == "99123456B" and is_valid_doc("99123456B")
    assert not is_valid_doc("99123456A") and not is_valid_doc("9912345B")
    assert normalize_name("Íñigo  Núñez-Ibáñez") == "inigo nunez ibanez"


@pytest.mark.parametrize("snap", SNAPSHOTS)
def test_value_formats(accounts, snap):
    for key, a in accounts[snap].items():
        if a.get("email"):
            assert normalize_email(a["email"]).split("@")[1] in ALLOWED_DOMAINS, key
        if a.get("phone"):
            assert any(re.fullmatch(f, a["phone"]) for f in PHONE_FORMATS), key
            digits = normalize_phone(a["phone"])
            assert digits and digits.startswith("0"), key
        if a.get("postal_code"):
            assert a["postal_code"] in CAPITAL_POSTAL_CODES, key
        if a["scenario"] == "ORG":
            assert re.fullmatch(r"EMP\d{6}", a["doc_id"]), key
        elif a.get("doc_id") and is_valid_doc(normalize_doc(a["doc_id"])):
            assert a["doc_id"] == PLACEHOLDER_DOC or a["doc_id"].startswith("99"), key


@pytest.mark.parametrize("snap", SNAPSHOTS)
def test_malformed_documents(person_accounts, snap):
    bad = Counter(a["doc_id"] for a in person_accounts[snap].values()
                  if a.get("doc_id") and not is_valid_doc(normalize_doc(a["doc_id"])))
    assert sum(bad.values()) == 40
    assert sorted(Counter(bad.values()).items()) == [(1, 20), (2, 10)]  # 20 alone, 10 pairs
    assert all(normalize_doc(d).startswith("99") for d in bad)


def test_dates(accounts):
    for snap in SNAPSHOTS:
        for key, a in accounts[snap].items():
            new_in_f2 = key not in accounts[F1]
            low, high = ("2026-06-01", "2026-06-07 23:59:59") if new_in_f2 else ("2023-01-01", "2026-05-31 23:59:59")
            assert low <= a["created_at"] <= high, key
            if "updated_at" in a:
                assert a["created_at"] <= a["updated_at"] <= f"{snap} 23:59:59", key


def test_one_document_per_person(person_accounts):
    for snap in SNAPSHOTS:
        docs = defaultdict(set)
        for a in person_accounts[snap].values():
            if a.get("doc_id"):
                docs[a["true_person_id"]].add(normalize_doc(a["doc_id"]))
        assert max(len(v) for v in docs.values()) == 1


def history_values(person_accounts):
    """Values each F2 person account has had in F1 or F2 (the matching rules see both)."""
    hist = {k: values(a) for k, a in person_accounts[F2].items()}
    for k, a in person_accounts[F1].items():
        hist[k] |= values(a)
    return hist


def sharing_pairs(person_accounts, snap):
    """Pairs of person accounts that share a non-placeholder value, by kind."""
    hist = history_values(person_accounts) if snap == F2 else {k: values(a) for k, a in person_accounts[F1].items()}
    by_value = defaultdict(list)
    for k, vals in hist.items():
        for v in vals:
            if v not in PLACEHOLDERS:
                by_value[v].append(k)
    pairs = Counter()
    for (kind, _), keys in by_value.items():
        assert len(keys) <= 3, (kind, keys)  # no value is frequent enough to trip the guard
        for x, y in combinations(sorted(keys), 2):
            a, b = person_accounts[snap][x], person_accounts[snap][y]
            same = a["true_person_id"] == b["true_person_id"]
            pairs[(a["scenario"] if same else f"{a['scenario']}|{b['scenario']}", kind, same)] += 1
    return pairs


EXPECTED_SHARING_F1 = {
    ("S1", "email", True): 400, ("S2", "email", True): 200, ("S5", "email", True): 60,
    ("S3", "doc", True): 150, ("S5", "doc", True): 60, ("S4", "phone", True): 120,
    ("S6|S6", "email", False): 40, ("S6b|S6b", "phone", False): 20,
    ("S12|S12", "email", False): 5, ("S13|S13", "email", False): 5,
}
EXPECTED_SHARING_F2 = {
    **EXPECTED_SHARING_F1,
    ("S0", "email", True): 20, ("S0", "doc", True): 20, ("S0", "phone", True): 20,  # E3
    ("S11", "email", True): 10, ("S11", "doc", True): 10,  # E4 bridge
}


@pytest.mark.parametrize("snap,expected", [(F1, EXPECTED_SHARING_F1), (F2, EXPECTED_SHARING_F2)])
def test_accounts_share_exactly_what_scenario_says(person_accounts, snap, expected):
    assert dict(sharing_pairs(person_accounts, snap)) == expected


@pytest.mark.parametrize("snap", SNAPSHOTS)
def test_same_name_and_postal_only_where_allowed(person_accounts, snap):
    groups = defaultdict(list)
    for a in person_accounts[snap].values():
        if a["postal_code"]:
            groups[(name_of(a), a["postal_code"])].append(a)
    across = Counter()
    for accs in groups.values():
        for a, b in combinations(accs, 2):
            if a["true_person_id"] != b["true_person_id"]:
                assert a["scenario"] == b["scenario"] and a["scenario"] in ("S7", "S12", "S13")
                across[a["scenario"]] += 1
    assert across["S7"] == 30
    s8 = [accs for accs in groups.values() if accs[0]["scenario"] == "S8"]
    assert sum(len(accs) == 2 for accs in s8) == 50


def test_placeholder_phone_users_have_different_first_names(person_accounts):
    firsts = {name_of(a).split()[0] for a in person_accounts[F1].values()
              if normalize_phone(a.get("phone")) == PLACEHOLDER_PHONE}
    assert len(firsts) >= 2


def test_e1_new_email_never_existed(person_accounts):
    seen_f1 = {v for a in person_accounts[F1].values() for v in values(a) if v[0] == "email"}
    for k, a in person_accounts[F2].items():
        if a["event"] == "E1":
            assert ("email", normalize_email(a["email"])) not in seen_f1, k
