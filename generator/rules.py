"""Value rules shared by the generator and its tests.

The normalisation here mirrors the SPEC (section 6.2) so the generator can
guarantee that values do not collide once normalised. The dbt project will
implement the same rules in SQL; these Python versions never feed dbt.
"""

import re
import unicodedata

DOC_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"

# Domains whose mailbox ignores dots and "+suffix" in the local part.
PROVIDER_DOMAINS = ("correo-g.example",)
PERSON_DOMAINS = ("correo.example", "mail.example", "correo-g.example")
SHOP_DOMAIN = "tienda.example"
ALLOWED_DOMAINS = PERSON_DOMAINS + (SHOP_DOMAIN,)

PLACEHOLDER_EMAIL = "sinemail@tienda.example"
PLACEHOLDER_DOC = "00000000T"
PLACEHOLDER_PHONE = "099999999"  # not listed on purpose: the frequency guard must catch it

# One postal code per provincial capital (40 of them). Only postal code, no street.
CAPITAL_POSTAL_CODES = (
    "28001", "08001", "46001", "41001", "50001", "29001", "30001", "07001",
    "35001", "48001", "03001", "14001", "47001", "01001", "15001", "18001",
    "33001", "38001", "31001", "04001", "20001", "09001", "02001", "39001",
    "12001", "26001", "06001", "37001", "21001", "25001", "43001", "24001",
    "11001", "23001", "32001", "17001", "27001", "10001", "19001", "45001",
)


def doc_letter(number: int) -> str:
    return DOC_LETTERS[number % 23]


def normalize_email(raw):
    if not raw:
        return None
    value = re.sub(r"\s", "", raw).lower()
    if not re.fullmatch(r"[^@]+@[^@]+\.[^@]+", value):
        return None
    local, domain = value.split("@")
    if domain in PROVIDER_DOMAINS:
        local = local.split("+")[0].replace(".", "")
    return f"{local}@{domain}"


def normalize_phone(raw):
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 13 and digits.startswith("0034"):
        digits = digits[4:]
    elif len(digits) == 11 and digits.startswith("34"):
        digits = digits[2:]
    return digits if len(digits) == 9 else None


def normalize_doc(raw):
    if not raw:
        return None
    return re.sub(r"[\s.\-]", "", raw).upper()


def is_valid_doc(normalized) -> bool:
    if not normalized or not re.fullmatch(r"\d{8}[A-Z]", normalized):
        return False
    return doc_letter(int(normalized[:8])) == normalized[8]


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def normalize_name(raw):
    if not raw:
        return None
    no_accents = strip_accents(raw.lower())
    return " ".join(re.sub(r"[^a-z]", " ", no_accents).split()) or None


def format_phone(digits: str, style: int) -> str:
    """Write a 9-digit phone in one of the five raw styles of SPEC 5.1."""
    a, b, c = digits[:3], digits[3:6], digits[6:]
    return (
        digits,
        f"{a} {b} {c}",
        f"{a}-{b}-{c}",
        f"+34 {a} {b} {c}",
        f"0034{digits}",
    )[style]


PHONE_STYLES = 5
