from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Source = Literal["crm", "erp"]


class CrmItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | str
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    amount: Decimal | None = None
    updated_at: datetime | None = None
    status: str | None = None


class ErpContacts(BaseModel):
    phones: list[str | None] = Field(default_factory=list)
    emails: list[str | None] = Field(default_factory=list)


class ErpItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    code: int | str
    full_name: str | None = None
    contacts: ErpContacts | None = None
    balance: Decimal | None = None
    changed: datetime | None = None


class RawPage(BaseModel):
    model_config = ConfigDict(extra="ignore")

    total_pages: int = 1
    items: list[dict[str, object]] = Field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Record:
    source: Source
    name: str
    phones: frozenset[str]
    emails: frozenset[str]
    amount: Decimal
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class Client:
    name: str
    phones: tuple[str, ...]
    emails: tuple[str, ...]
    amount: Decimal
    sources: tuple[Source, ...]


@dataclass(frozen=True, slots=True)
class Stats:
    crm_fetched: int
    erp_fetched: int
    records_dropped: int
    duplicates_merged: int
    unique_clients: int


@dataclass(frozen=True, slots=True)
class MergeResult:
    clients: list[Client]
    service_contacts: frozenset[str]
