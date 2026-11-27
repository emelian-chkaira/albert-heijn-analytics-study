"""Adapter: read the open-data snapshot files saved by ``open_data_client``."""

import json
from pathlib import Path


class SnapshotOpenData:
    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def _read(self, name: str) -> list[dict]:
        return json.loads((self._folder / f"{name}.json").read_text())

    def stores(self) -> list[dict]:
        return self._read("stores")

    def products(self) -> list[dict]:
        return self._read("products")

    def prices(self) -> list[dict]:
        return self._read("prices")
