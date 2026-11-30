from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from decimal import Decimal

from client_merge.dsu import DisjointSet
from client_merge.models import Client, MergeResult, Record, Source

SERVICE_THRESHOLD = 3


def _index_contacts(records: Sequence[Record]) -> dict[str, list[int]]:
    index: dict[str, list[int]] = defaultdict(list)
    for position, record in enumerate(records):
        for contact in record.phones | record.emails:
            index[contact].append(position)
    return index


def _link(size: int, index: dict[str, list[int]], skip: frozenset[str] | set[str]) -> DisjointSet:
    groups = DisjointSet(size)
    for contact, positions in index.items():
        if contact in skip:
            continue
        for other in positions[1:]:
            groups.union(positions[0], other)
    return groups


def find_service_contacts(
    records: Sequence[Record], index: dict[str, list[int]], threshold: int = SERVICE_THRESHOLD
) -> frozenset[str]:
    # Контакт общий, если после снятия всех кандидатов его записи остаются в threshold и более
    # разных компонентах. Так несколько записей одного человека не считаются спамом.
    candidates = {c for c, positions in index.items() if len(positions) >= threshold}
    groups = _link(len(records), index, candidates)
    return frozenset(
        contact
        for contact in candidates
        if len({groups.find(p) for p in index[contact]}) >= threshold
    )


def _build_client(group: Sequence[Record], service: frozenset[str]) -> Client:
    freshest = max(group, key=lambda r: (r.updated_at, r.name))
    phones = {p for r in group for p in r.phones} - service
    emails = {e for r in group for e in r.emails} - service
    sources: set[Source] = {r.source for r in group}
    return Client(
        name=freshest.name,
        phones=tuple(sorted(phones)),
        emails=tuple(sorted(emails)),
        amount=sum((r.amount for r in group), Decimal(0)),
        sources=tuple(sorted(sources)),
    )


def merge_records(records: Sequence[Record]) -> MergeResult:
    index = _index_contacts(records)
    service = find_service_contacts(records, index)
    groups = _link(len(records), index, service)

    buckets: dict[int, list[Record]] = defaultdict(list)
    for position, record in enumerate(records):
        buckets[groups.find(position)].append(record)

    clients = [_build_client(group, service) for group in buckets.values()]
    clients.sort(key=lambda c: (c.phones, c.emails, c.name))
    return MergeResult(clients=clients, service_contacts=service)
