from __future__ import annotations

import logging

from client_merge.config import Settings
from client_merge.pipeline import run


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run(Settings.from_env())


if __name__ == "__main__":
    main()
