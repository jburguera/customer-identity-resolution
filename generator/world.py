"""Builds the synthetic world: persons, accounts per scenario, snapshot 2 changes.

Each scenario (S0 to S13) is one way in which accounts of the same person, or of
different people, can look alike; E1 to E4 are what happens between snapshots.
In the comments, F1 and F2 are the first and the second snapshot. Every random
choice goes through one seeded `random.Random` and one seeded Faker, and nothing
iterates over a set, so the same seed always gives the same output.
"""

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from faker import Faker

from .rules import (
    CAPITAL_POSTAL_CODES,
    DOC_LETTERS,
    PERSON_DOMAINS,
    PHONE_STYLES,
    PLACEHOLDER_DOC,
    PLACEHOLDER_EMAIL,
    PLACEHOLDER_PHONE,
    PROVIDER_DOMAINS,
    doc_letter,
    format_phone,
    normalize_email,
    normalize_name,
    normalize_phone,
    strip_accents,
)

F1_DATE, F2_DATE = "2026-05-31", "2026-06-07"
F1_START, F1_END = datetime(2023, 1, 1), datetime(2026, 5, 31, 23, 59, 59)
F2_START, F2_END = datetime(2026, 6, 1), datetime(2026, 6, 7, 23, 59, 59)

# Share of accounts that carry each optional value.
RATES = {
    "webshop": {"email": 1.0, "phone": 0.6, "postal": 0.7},
    "pos": {"phone": 0.85, "email": 0.4, "doc": 0.3, "postal": 0.6},
    "erp": {"doc": 1.0, "email": 0.7, "phone": 0.5, "postal": 0.9},
}

AUTO = object()  # "use the optional-data rate for this field"


@dataclass(eq=False)
class Person:
    pid: str
    scenario: str
    first: str
    surname1: str
    surname2: str
    postal: str
    doc: str = None


@dataclass(eq=False)
class Account:
    system: str
    person: Person  # None for organizations and test accounts
    scenario: str
    created_at: datetime
    fields: dict
    event: str = ""
    special: str = ""  # tag of the special case applied
    account_id: str = None

    @property
    def key(self):
        return (self.system, self.account_id)


@dataclass
class World:
    f1_accounts: list = field(default_factory=list)
    f2_accounts: list = field(default_factory=list)
    f1_rows: dict = field(default_factory=dict)  # snapshot 1 rows, frozen before F2 changes
    decisions: list = field(default_factory=list)
    orders: dict = field(default_factory=dict)
    tickets: dict = field(default_factory=dict)


class Builder:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.fake = Faker("es_ES")
        self.fake.seed_instance(seed)
        # Normalised values already handed out, to avoid accidental repeats.
        self.used_emails, self.used_phones, self.used_docs = set(), set(), set()
        self.used_combos = set()  # (first given name, first surname, postal code)
        self.person_count = 0

    # ---------------------------------------------------------------- values

    def rand_dt(self, start: datetime, end: datetime) -> datetime:
        return start + timedelta(seconds=self.rng.randint(0, int((end - start).total_seconds())))

    def new_person(self, scenario, avoid_initial=None) -> Person:
        while True:
            first = self.fake.first_name()
            s1, s2 = self.fake.last_name(), self.fake.last_name()
            if s1 == s2 or (avoid_initial and normalize_name(first)[0] == avoid_initial):
                continue
            postal = self.rng.choice(CAPITAL_POSTAL_CODES)
            combo = (normalize_name(first).split()[0], normalize_name(s1), postal)
            if combo in self.used_combos:
                continue
            self.used_combos.add(combo)
            return self._person(scenario, first, s1, s2, postal)

    def twin_person(self, other: Person) -> Person:
        """A different person with the same name and postal code (S7, S12, S13)."""
        return self._person(other.scenario, other.first, other.surname1, other.surname2, other.postal)

    def _person(self, scenario, first, s1, s2, postal) -> Person:
        self.person_count += 1
        return Person(f"TP{self.person_count:05d}", scenario, first, s1, s2, postal)

    def other_postal(self, p: Person) -> str:
        """A second postal code for the person whose combination is still free (S11)."""
        while True:
            postal = self.rng.choice(CAPITAL_POSTAL_CODES)
            combo = (normalize_name(p.first).split()[0], normalize_name(p.surname1), postal)
            if postal != p.postal and combo not in self.used_combos:
                self.used_combos.add(combo)
                return postal

    def new_email(self, p: Person, domain=None) -> str:
        first = normalize_name(p.first).split()[0]
        last = normalize_name(p.surname1).replace(" ", "")
        while True:
            pattern = self.rng.choice(("{f}.{l}", "{f}{l}", "{i}{l}", "{f}_{l}"))
            local = pattern.format(f=first, l=last, i=first[0]) + str(self.rng.randint(1, 9999))
            email = f"{local}@{domain or self.rng.choice(PERSON_DOMAINS)}"
            norm = normalize_email(email)
            if norm not in self.used_emails:
                self.used_emails.add(norm)
                return email

    def new_phone_digits(self) -> str:
        while True:
            digits = "0" + "".join(str(self.rng.randint(0, 9)) for _ in range(8))
            if digits != PLACEHOLDER_PHONE and digits not in self.used_phones:
                self.used_phones.add(digits)
                return digits

    def new_phone(self) -> str:
        return format_phone(self.new_phone_digits(), self.rng.randrange(PHONE_STYLES))

    def new_doc(self) -> str:
        while True:
            number = 99_000_000 + self.rng.randrange(1_000_000)
            doc = f"{number:08d}{doc_letter(number)}"
            if doc not in self.used_docs:
                self.used_docs.add(doc)
                return doc

    def malformed_doc(self) -> str:
        """Wrong control letter, or one digit short."""
        while True:
            number = 99_000_000 + self.rng.randrange(1_000_000)
            if self.rng.random() < 0.5:
                wrong = [c for c in DOC_LETTERS if c != doc_letter(number)]
                doc = f"{number:08d}{self.rng.choice(wrong)}"
            else:
                doc = f"{number // 10:07d}{self.rng.choice(DOC_LETTERS)}"
            if doc not in self.used_docs:
                self.used_docs.add(doc)
                return doc

    def person_doc(self, p: Person) -> str:
        if p.doc is None:
            p.doc = self.new_doc()
        return p.doc

    # ----------------------------------------------------------------- names

    def name(self, p: Person, variants=False, omit_second=False, structural=False):
        """Return (first, last). Variants keep the name compatible."""
        first, s1, s2 = p.first, p.surname1, p.surname2
        if structural:
            omit_second = omit_second or self.rng.random() < 0.3
            if len(s1) >= 6 and s1.isalpha() and self.rng.random() < 0.3:
                spots = [i for i in range(len(s1) - 1) if s1[i] != s1[i + 1]]
                i = self.rng.choice(spots)
                s1 = s1[:i] + s1[i + 1] + s1[i] + s1[i + 2:]
        last = s1 if omit_second else f"{s1} {s2}"
        if variants:
            case = self.rng.choice(("keep", "lower", "upper"))
            if case != "keep":
                first, last = (getattr(x, case)() for x in (first, last))
            if self.rng.random() < 0.3:
                first, last = (strip_accents(x) for x in (first, last))
            if self.rng.random() < 0.3 and " " in last:
                last = last.replace(" ", "  ", 1)
        return first, last

    # -------------------------------------------------------------- accounts

    def pick(self, system, fld, value, p):
        if value is not AUTO:
            return value or ""
        if self.rng.random() >= RATES[system].get(fld, 0.0):
            return ""
        if fld == "email":
            return self.new_email(p)
        if fld == "phone":
            return self.new_phone()
        if fld == "doc":
            return self.person_doc(p)
        return p.postal

    def account(self, system, p, name=None, email=AUTO, phone=AUTO, doc=AUTO, postal=AUTO,
                window=(F1_START, F1_END), scenario=None) -> Account:
        first, last = name or self.name(p)
        created = self.rand_dt(*window)
        if system == "webshop":
            fields = {
                "email": self.pick(system, "email", email, p),
                "first_name": first,
                "last_name": last,
                "phone": self.pick(system, "phone", phone, p),
                "postal_code": self.pick(system, "postal", postal, p),
                "created_at": created,
                "updated_at": self.rand_dt(created, window[1]),
            }
        elif system == "pos":
            fields = {
                "full_name": f"{first} {last}",
                "phone": self.pick(system, "phone", phone, p),
                "email": self.pick(system, "email", email, p),
                "postal_code": self.pick(system, "postal", postal, p),
                "doc_id": self.pick(system, "doc", doc, p),
                "created_at": created,
            }
        else:
            fields = {
                "contact_type": "person",
                "legal_name": f"{first} {last}",
                "doc_id": self.pick(system, "doc", doc, p),
                "email": self.pick(system, "email", email, p),
                "phone": self.pick(system, "phone", phone, p),
                "postal_code": self.pick(system, "postal", postal, p),
                "created_at": created,
            }
        return Account(system, p, scenario or p.scenario, created, fields)

    def email_variant(self, email: str, provider_tricks: bool) -> str:
        """Same mailbox written differently: case, spaces and, at the provider, dots or +suffix."""
        local, domain = email.split("@")
        if provider_tricks:
            if self.rng.random() < 0.5 and len(local) > 2:
                i = self.rng.randint(1, len(local) - 1)
                local = local[:i] + "." + local[i:]
            else:
                local = local + "+" + self.rng.choice(("bici", "tienda", "promo", "taller"))
        style = self.rng.choice(("title", "upper", "domain"))
        if style == "title":
            local = local[:1].upper() + local[1:]
            domain = domain[:1].upper() + domain[1:]
        elif style == "upper":
            local = local.upper()
        else:
            domain = domain.title()
        return " " * self.rng.randint(0, 2) + f"{local}@{domain}" + " " * self.rng.randint(1, 2)


# ====================================================================== build


def build(seed: int) -> World:
    b = Builder(seed)
    world = World()
    accounts = []  # snapshot 1, in creation order
    pairs = {}  # account pairs the reviewer decides on in snapshot 2

    def add(*accs):
        accounts.extend(accs)
        return accs

    # S0: one account per person
    s0 = {system: [] for system in ("webshop", "pos", "erp")}
    for system, n in (("webshop", 600), ("pos", 450), ("erp", 250)):
        for _ in range(n):
            s0[system] += add(b.account(system, b.new_person("S0")))

    # S1: same email, webshop + pos
    s1_webshop = []
    for _ in range(400):
        p = b.new_person("S1")
        email = b.new_email(p)
        w, _ = add(
            b.account("webshop", p, b.name(p, variants=True), email=email),
            b.account("pos", p, b.name(p, variants=True, structural=True), email=email),
        )
        s1_webshop.append(w)

    # S2: same mailbox written differently, webshop + erp
    for _ in range(200):
        p = b.new_person("S2")
        domain = PROVIDER_DOMAINS[0] if b.rng.random() < 0.5 else b.rng.choice(PERSON_DOMAINS[:2])
        email = b.new_email(p, domain)
        tricks = domain in PROVIDER_DOMAINS
        add(
            b.account("webshop", p, b.name(p, variants=True), email=b.email_variant(email, False)),
            b.account("erp", p, b.name(p, variants=True, structural=True),
                      email=b.email_variant(email, tricks)),
        )

    # S3: same valid document, pos + erp
    for _ in range(150):
        p = b.new_person("S3")
        doc = b.person_doc(p)
        add(
            b.account("pos", p, b.name(p, variants=True), doc=doc),
            b.account("erp", p, b.name(p, variants=True, structural=True), doc=doc),
        )

    # S4: same phone in two different formats, webshop + pos
    for _ in range(120):
        p = b.new_person("S4")
        digits = b.new_phone_digits()
        style_a, style_b = b.rng.sample(range(PHONE_STYLES), 2)
        add(
            b.account("webshop", p, b.name(p, variants=True), phone=format_phone(digits, style_a)),
            b.account("pos", p, b.name(p, variants=True, structural=True),
                      phone=format_phone(digits, style_b)),
        )

    # S5: chain: A-B share email, B-C share document, A-C nothing.
    # A always drops the second surname so A and C never have the same full name.
    for _ in range(60):
        p = b.new_person("S5")
        email, doc = b.new_email(p), b.person_doc(p)
        add(
            b.account("webshop", p, b.name(p, variants=True, structural=True, omit_second=True),
                      email=email),
            b.account("pos", p, b.name(p, variants=True), email=email, doc=doc),
            b.account("erp", p, b.name(p, variants=True), doc=doc),
        )

    # S6: two people share an email; first names start with different letters
    pairs["S6"] = []
    for _ in range(40):
        x = b.new_person("S6")
        y = b.new_person("S6", avoid_initial=normalize_name(x.first)[0])
        email = b.new_email(x)
        pairs["S6"].append(add(b.account("webshop", x, email=email), b.account("pos", y, email=email)))

    # S6b: two people share a phone, both in pos
    pairs["S6b"] = []
    for _ in range(20):
        x = b.new_person("S6b")
        y = b.new_person("S6b", avoid_initial=normalize_name(x.first)[0])
        digits = b.new_phone_digits()
        style_a, style_b = b.rng.sample(range(PHONE_STYLES), 2)
        pairs["S6b"].append(add(
            b.account("pos", x, phone=format_phone(digits, style_a)),
            b.account("pos", y, phone=format_phone(digits, style_b)),
        ))

    # S7: two different people with the same full name and postal code
    pairs["S7"] = []
    for _ in range(30):
        x = b.new_person("S7")
        y = b.twin_person(x)
        pairs["S7"].append(add(
            b.account("pos", x, postal=x.postal),
            b.account("erp", y, postal=y.postal),
        ))

    # S8: same person, same full name and postal code, no contact value in common
    pairs["S8"] = []
    for _ in range(50):
        p = b.new_person("S8")
        pairs["S8"].append(add(
            b.account("pos", p, postal=p.postal, doc=None),  # one document per person
            b.account("erp", p, postal=p.postal),
        ))

    # S11: duplicate invisible in F1: A has one surname and another postal code
    s11 = []
    for _ in range(10):
        p = b.new_person("S11")
        a, e = add(
            b.account("webshop", p, b.name(p, omit_second=True), postal=b.other_postal(p)),
            b.account("erp", p, postal=p.postal),
        )
        s11.append((p, a, e))

    # S12: father and son: same name and email, no document (wrong merge on purpose)
    pairs["S12"] = []
    for _ in range(5):
        x = b.new_person("S12")
        y = b.twin_person(x)
        email = b.new_email(x)
        pairs["S12"].append(add(
            b.account("webshop", x, email=email),
            b.account("pos", y, email=email, doc=None),
        ))

    # S13: like S12 but both carry different valid documents
    for _ in range(5):
        x = b.new_person("S13")
        y = b.twin_person(x)
        email = b.new_email(x)
        add(
            b.account("pos", x, email=email, doc=b.person_doc(x)),
            b.account("erp", y, email=email, doc=b.person_doc(y)),
        )

    # Organizations (erp companies). The first 10 always have an email: webshop reuses it.
    orgs = []
    for n in range(1, 61):
        created = b.rand_dt(F1_START, F1_END)
        orgs.append(Account("erp", None, "ORG", created, {
            "contact_type": "company",
            "legal_name": b.fake.company(),
            "doc_id": f"EMP{n:06d}",
            "email": f"contacto{n:03d}@mail.example" if n <= 10 or b.rng.random() < 0.7 else "",
            "phone": b.new_phone() if b.rng.random() < 0.5 else "",
            "postal_code": b.rng.choice(CAPITAL_POSTAL_CODES) if b.rng.random() < 0.9 else "",
            "created_at": created,
        }))
    add(*orgs)

    # Test / internal webshop accounts
    tests = []
    for n in range(1, 16):
        created = b.rand_dt(F1_START, F1_END)
        tests.append(Account("webshop", None, "TEST", created, {
            "email": f"qa+{n}@tienda.example",
            "first_name": "Prueba",
            "last_name": f"Interna {n}",
            "phone": "",
            "postal_code": "",
            "created_at": created,
            "updated_at": b.rand_dt(created, F1_END),
        }))
    add(*tests)

    # Special cases on S0 accounts, in groups that do not overlap
    pos0 = b.rng.sample(s0["pos"], len(s0["pos"]))
    erp0 = b.rng.sample(s0["erp"], len(s0["erp"]))
    web0 = b.rng.sample(s0["webshop"], len(s0["webshop"]))
    for acc in pos0[:30]:
        acc.fields["email"], acc.special = PLACEHOLDER_EMAIL, "placeholder_email"
    for acc in pos0[30:42]:
        acc.fields["phone"] = format_phone(PLACEHOLDER_PHONE, b.rng.randrange(PHONE_STYLES))
        acc.special = "placeholder_phone"
    for acc in erp0[:25]:
        acc.fields["doc_id"], acc.special = PLACEHOLDER_DOC, "placeholder_doc"
    for acc in pos0[42:52] + erp0[25:35]:
        acc.fields["doc_id"], acc.special = b.malformed_doc(), "malformed_doc"
    for acc_pos, acc_erp in zip(pos0[52:62], erp0[35:45]):
        bad = b.malformed_doc()
        for acc in (acc_pos, acc_erp):
            acc.fields["doc_id"], acc.special = bad, "malformed_doc_pair"
    for acc, org in zip(web0[:10], orgs[:10]):
        acc.fields["email"], acc.special = org.fields["email"], "company_email"

    assign_ids(b, accounts, {})
    world.f1_accounts = list(accounts)
    world.f1_rows = {id(a): dict(a.fields) for a in accounts}

    # ---------------------------------------------------------- snapshot 2
    def free(pool):
        return [a for a in pool if not a.special]

    web0_free, pos0_free, erp0_free = free(web0[10:]), free(pos0[62:]), free(erp0[45:])
    new_accounts = []
    f2 = (F2_START, F2_END)

    # E1: 80 webshop accounts change email (40 S0, 40 S1)
    for acc in web0_free[:40] + b.rng.sample(s1_webshop, 40):
        acc.fields["email"] = b.new_email(acc.person)
        acc.fields["updated_at"] = b.rand_dt(max(F2_START, acc.created_at), F2_END)
        acc.event = "E1"

    # E3: 60 S0 persons open a second account in another system
    for acc in web0_free[40:60]:  # share email; new account in pos
        new_accounts.append(b.account("pos", acc.person, b.name(acc.person, True, structural=True),
                                      email=acc.fields["email"], window=f2))
    for acc in erp0_free[:20]:  # share document; new account in pos
        new_accounts.append(b.account("pos", acc.person, b.name(acc.person, True, structural=True),
                                      doc=acc.fields["doc_id"], window=f2))
    with_phone = [a for a in pos0_free if a.fields["phone"]][:20]
    for acc in with_phone:  # share phone; new account in webshop, in another format
        digits = normalize_phone(acc.fields["phone"])
        style = b.rng.choice([s for s in range(PHONE_STYLES)
                              if format_phone(digits, s) != acc.fields["phone"]])
        new_accounts.append(b.account("webshop", acc.person,
                                      b.name(acc.person, True, structural=True),
                                      phone=format_phone(digits, style), window=f2))
    for acc in new_accounts:
        acc.event = "E3"

    # E4: bridge account in pos: email of A and document of B
    for p, a, e in s11:
        bridge = b.account("pos", p, b.name(p, variants=True), email=a.fields["email"],
                           doc=e.fields["doc_id"], window=f2)
        bridge.event = "E4"
        new_accounts.append(bridge)

    # E2: 150 brand-new persons with one account
    for system, n in (("webshop", 70), ("pos", 50), ("erp", 30)):
        for _ in range(n):
            new_accounts.append(b.account(system, b.new_person("E2"), window=f2))

    assign_ids(b, new_accounts, {s: sum(a.system == s for a in accounts) for s in RATES})
    world.f2_accounts = accounts + new_accounts

    # Reviewer decisions, all correct, dated in the F2 week
    chosen = (
        [(pair, "keep_apart", "Personas distintas que comparten correo") for pair in b.rng.sample(pairs["S6"], 30)]
        + [(pair, "keep_apart", "Personas distintas que comparten teléfono") for pair in b.rng.sample(pairs["S6b"], 15)]
        + [(pair, "keep_apart", "Mismo nombre y código postal, personas distintas") for pair in pairs["S7"]]
        + [(pair, "keep_apart", "Padre e hijo con el mismo nombre y correo") for pair in pairs["S12"]]
        + [(pair, "merge", "Misma persona confirmada por la tienda") for pair in b.rng.sample(pairs["S8"], 40)]
    )
    for (acc_a, acc_b), decision, note in chosen:
        world.decisions.append({
            "a_source": acc_a.system, "a_account_id": acc_a.account_id,
            "b_source": acc_b.system, "b_account_id": acc_b.account_id,
            "decision": decision,
            "decided_by": b.rng.choice(("revisor_01", "revisor_02", "revisor_03")),
            "decided_at": b.rand_dt(F2_START, F2_END),
            "note": note,
        })
    world.decisions.sort(key=lambda d: d["decided_at"])

    build_sales(b, world, tests)
    return world


def assign_ids(b: Builder, accounts, offsets):
    """Shuffle within each system and number from 1 (or after the existing ones)."""
    for system in ("webshop", "pos", "erp"):
        mine = [a for a in accounts if a.system == system]
        start = offsets.get(system, 0)
        for n, acc in enumerate(b.rng.sample(mine, len(mine)), start=start + 1):
            acc.account_id = f"C{n:06d}" if system == "erp" else str(n)


# ====================================================================== sales

SALES_START = datetime(2024, 1, 1)
STORES = ("T01", "T02", "T03", "T04", "T05", "T06")


def amount(b: Builder, kind: str) -> str:
    low, high = {"bike": (300, 3000), "accessory": (5, 150), "repair": (20, 250)}[kind]
    return f"{b.rng.randint(low * 100, high * 100) / 100:.2f}"


def build_sales(b: Builder, world: World, tests):
    f1_web = [a for a in world.f1_accounts if a.system == "webshop" and a.person]
    f2_web = [a for a in world.f2_accounts if a.system == "webshop" and a.person]
    f1_pos = [a for a in world.f1_accounts if a.system == "pos" and a.person]
    f2_pos = [a for a in world.f2_accounts if a.system == "pos" and a.person]

    def when(acc, start, end):
        return b.rand_dt(max(start, acc.created_at) if acc else start, end)

    def order(acc, start, end):
        return {"account_id": acc.account_id, "ordered_at": when(acc, start, end),
                "total_eur": amount(b, "bike" if b.rng.random() < 0.3 else "accessory"),
                "status": "completed"}

    def ticket(acc, start, end):
        kind = "repair" if b.rng.random() < 0.25 else "sale"
        product = "repair" if kind == "repair" else ("bike" if b.rng.random() < 0.3 else "accessory")
        return {"customer_id": acc.account_id if acc else "", "store_code": b.rng.choice(STORES),
                "sold_at": when(acc, start, end), "total_eur": amount(b, product), "kind": kind}

    def batch(rows, id_col, start_id, refunded=0):
        rows.sort(key=lambda r: r[next(k for k in r if k.endswith("_at"))])
        for n, row in enumerate(rows, start=start_id):
            row[id_col] = str(n)
        for row in b.rng.sample(rows, refunded):
            row["status"] = "refunded"
        return rows

    # Webshop orders: 3 % refunded in each batch; 30 from test accounts only in F1
    old = [order(b.rng.choice(tests), SALES_START, F1_END) for _ in range(30)]
    old += [order(b.rng.choice(f1_web), SALES_START, F1_END) for _ in range(8970)]
    old = batch(old, "order_id", 1, refunded=270)
    new = batch([order(b.rng.choice(f2_web), F2_START, F2_END) for _ in range(300)],
                "order_id", 9001, refunded=9)
    world.orders = {F1_DATE: old, F2_DATE: old + new}

    # Pos tickets: anonymous ones have no customer
    old = [ticket(None, SALES_START, F1_END) for _ in range(1500)]
    old += [ticket(b.rng.choice(f1_pos), SALES_START, F1_END) for _ in range(5500)]
    old = batch(old, "ticket_id", 1)
    new = [ticket(None, F2_START, F2_END) for _ in range(50)]
    new += [ticket(b.rng.choice(f2_pos), F2_START, F2_END) for _ in range(200)]
    new = batch(new, "ticket_id", 7001)
    world.tickets = {F1_DATE: old, F2_DATE: old + new}
