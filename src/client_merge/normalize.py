from __future__ import annotations

import re
from collections.abc import Iterable

_NON_DIGITS = re.compile(r"\D")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_phone(raw: str | None) -> str | None:
    if not raw:
        return None
    digits = _NON_DIGITS.sub("", raw)
    if len(digits) == 11 and digits[0] in "78":
        digits = digits[1:]
    if len(digits) != 10:
        return None
    return f"+7{digits}"


def normalize_email(raw: str | None) -> str | None:
    if not raw:
        return None
    email = raw.strip().lower()
    return email if _EMAIL.match(email) else None


def normalize_phones(raw: Iterable[str | None]) -> frozenset[str]:
    return frozenset(p for p in map(normalize_phone, raw) if p)


def normalize_emails(raw: Iterable[str | None]) -> frozenset[str]:
    return frozenset(e for e in map(normalize_email, raw) if e)
