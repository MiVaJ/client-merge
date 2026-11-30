from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BASE_URL = "https://test.ooobs.ru/api/v3"
DEFAULT_OUTPUT = "public/clients.json"


@dataclass(frozen=True, slots=True)
class Settings:
    base_url: str
    token: str
    output_path: Path

    @classmethod
    def from_env(cls) -> Settings:
        token = os.environ.get("API_TOKEN")
        if not token:
            raise RuntimeError("API_TOKEN is not set")
        return cls(
            base_url=os.environ.get("API_BASE_URL", DEFAULT_BASE_URL),
            token=token,
            output_path=Path(os.environ.get("OUTPUT_PATH", DEFAULT_OUTPUT)),
        )
