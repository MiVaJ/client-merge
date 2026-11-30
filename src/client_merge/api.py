from __future__ import annotations

import logging
import time
from types import TracebackType
from typing import Self, TypeVar

import httpx
from pydantic import BaseModel

from client_merge.models import RawPage

logger = logging.getLogger(__name__)

ItemT = TypeVar("ItemT", bound=BaseModel)

RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
MAX_ATTEMPTS = 5
TIMEOUT_SECONDS = 15.0


class ApiClient:
    def __init__(self, base_url: str, token: str) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            headers={"X-Auth-Token": token},
            timeout=TIMEOUT_SECONDS,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._http.close()

    def fetch_all(self, endpoint: str, model: type[ItemT]) -> list[ItemT]:
        first = self._fetch_page(endpoint, 1)
        raw_items = list(first.items)
        for page in range(2, first.total_pages + 1):
            raw_items.extend(self._fetch_page(endpoint, page).items)
        logger.info("%s fetched %d items in %d pages", endpoint, len(raw_items), first.total_pages)
        return [model.model_validate(raw) for raw in raw_items]

    def _fetch_page(self, endpoint: str, page: int) -> RawPage:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            response = self._http.get(f"/{endpoint}", params={"page": page})
            if response.status_code in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
                time.sleep(2**attempt * 0.25)
                continue
            response.raise_for_status()
            return RawPage.model_validate(response.json())
        raise RuntimeError("unreachable")
