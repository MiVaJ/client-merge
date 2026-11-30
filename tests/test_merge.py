from datetime import UTC, datetime
from decimal import Decimal

from client_merge.merge import merge_records
from client_merge.models import CrmItem, ErpContacts, ErpItem, Record, Source
from client_merge.pipeline import build_payload


def make_record(
    name: str,
    phones: set[str],
    emails: set[str],
    amount: int = 100,
    day: int = 1,
    source: Source = "crm",
) -> Record:
    return Record(
        source=source,
        name=name,
        phones=frozenset(phones),
        emails=frozenset(emails),
        amount=Decimal(amount),
        updated_at=datetime(2026, 1, day, tzinfo=UTC),
    )


def test_transitive_merge_across_sources() -> None:
    records = [
        make_record("A", {"+79990000001"}, set(), day=1),
        make_record("B", {"+79990000001"}, {"a@x.ru"}, day=3, source="erp"),
        make_record("C", set(), {"a@x.ru"}, day=2),
    ]
    clients = merge_records(records).clients
    assert len(clients) == 1
    assert clients[0].name == "B"
    assert clients[0].amount == Decimal(300)
    assert clients[0].sources == ("crm", "erp")


def test_service_contact_is_not_merged_or_exposed() -> None:
    shared = "info@corp.ru"
    records = [make_record(str(i), {f"+7999000000{i}"}, {shared}) for i in range(3)]
    result = merge_records(records)
    assert result.service_contacts == {shared}
    assert len(result.clients) == 3
    assert all(shared not in c.emails for c in result.clients)


def test_same_person_with_three_records_is_not_service() -> None:
    records = [
        make_record("A", {"+79990000001"}, {"a@x.ru"}),
        make_record("A", {"+79990000001"}, {"a@x.ru"}),
        make_record("A", {"+79990000001"}, set()),
    ]
    result = merge_records(records)
    assert not result.service_contacts
    assert len(result.clients) == 1


def test_payload_stats_drop_spam_and_invalid() -> None:
    crm = [
        CrmItem(id=1, name="Ivan", phone="8 999 000 00 01", amount=Decimal(150), status="new"),
        CrmItem(id=2, name="Bot", phone="+79990000009", status="spam"),
        CrmItem(id=3, name="Nobody", phone="12", email="bad"),
    ]
    erp = [
        ErpItem(
            code="c1",
            full_name="Ivan P",
            contacts=ErpContacts(phones=["+79990000001"], emails=[]),
            balance=Decimal(100),
        )
    ]
    payload, _ = build_payload(crm, erp)
    assert payload["stats"] == {
        "crm_fetched": 3,
        "erp_fetched": 1,
        "records_dropped": 2,
        "duplicates_merged": 1,
        "unique_clients": 1,
    }


def test_small_clients_are_excluded_but_counted_as_merged() -> None:
    crm = [
        CrmItem(id=1, phone="+79990000001", amount=Decimal(199)),
        CrmItem(id=2, phone="+79990000002", amount=Decimal(100)),
        CrmItem(id=3, phone="+79990000002", amount=Decimal(100)),
    ]
    payload, _ = build_payload(crm, [])
    assert payload["stats"] == {
        "crm_fetched": 3,
        "erp_fetched": 0,
        "records_dropped": 0,
        "duplicates_merged": 1,
        "unique_clients": 1,
    }
