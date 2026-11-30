from __future__ import annotations

import json
import logging
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from client_merge.api import ApiClient
from client_merge.config import Settings
from client_merge.merge import merge_records
from client_merge.models import Client, CrmItem, ErpItem, Record, Stats
from client_merge.records import crm_to_record, erp_to_record

logger = logging.getLogger(__name__)

MIN_CLIENT_AMOUNT = Decimal(200)


def _number(value: Decimal) -> int | float:
    return int(value) if value == value.to_integral_value() else float(value)


def _serialize_client(client: Client) -> dict[str, object]:
    return {
        "name": client.name,
        "phones": list(client.phones),
        "emails": list(client.emails),
        "amount": _number(client.amount),
        "sources": list(client.sources),
    }


def build_payload(
    crm_items: list[CrmItem], erp_items: list[ErpItem]
) -> tuple[dict[str, object], frozenset[str]]:
    records: list[Record] = []
    for crm in crm_items:
        if (record := crm_to_record(crm)) is not None:
            records.append(record)
    for erp in erp_items:
        if (record := erp_to_record(erp)) is not None:
            records.append(record)

    result = merge_records(records)
    clients = [c for c in result.clients if c.amount >= MIN_CLIENT_AMOUNT]
    fetched = len(crm_items) + len(erp_items)
    stats = Stats(
        crm_fetched=len(crm_items),
        erp_fetched=len(erp_items),
        records_dropped=fetched - len(records),
        duplicates_merged=len(records) - len(result.clients),
        unique_clients=len(clients),
    )
    payload: dict[str, object] = {
        "clients": [_serialize_client(c) for c in clients],
        "stats": asdict(stats),
    }
    return payload, result.service_contacts


def write_payload(payload: dict[str, object], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(settings: Settings) -> None:
    with ApiClient(settings.base_url, settings.token) as api:
        crm_items = api.fetch_all("crm", CrmItem)
        erp_items = api.fetch_all("erp", ErpItem)

    payload, service_contacts = build_payload(crm_items, erp_items)
    write_payload(payload, settings.output_path)
    logger.info("stats %s", payload["stats"])
    logger.info("service contacts %s", ", ".join(sorted(service_contacts)))
