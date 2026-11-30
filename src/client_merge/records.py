from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from client_merge.models import CrmItem, ErpContacts, ErpItem, Record
from client_merge.normalize import normalize_emails, normalize_phones

SPAM_STATUS = "spam"
_EPOCH = datetime.min.replace(tzinfo=UTC)


def _utc(value: datetime | None) -> datetime:
    if value is None:
        return _EPOCH
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def crm_to_record(item: CrmItem) -> Record | None:
    if (item.status or "").strip().lower() == SPAM_STATUS:
        return None
    phones = normalize_phones([item.phone])
    emails = normalize_emails([item.email])
    if not phones and not emails:
        return None
    return Record(
        source="crm",
        name=(item.name or "").strip(),
        phones=phones,
        emails=emails,
        amount=item.amount or Decimal(0),
        updated_at=_utc(item.updated_at),
    )


def erp_to_record(item: ErpItem) -> Record | None:
    contacts = item.contacts or ErpContacts()
    phones = normalize_phones(contacts.phones)
    emails = normalize_emails(contacts.emails)
    if not phones and not emails:
        return None
    return Record(
        source="erp",
        name=(item.full_name or "").strip(),
        phones=phones,
        emails=emails,
        amount=item.balance or Decimal(0),
        updated_at=_utc(item.changed),
    )
