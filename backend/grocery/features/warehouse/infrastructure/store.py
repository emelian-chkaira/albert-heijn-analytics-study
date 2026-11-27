"""Where the analysis datasets live: Parquet files in the artifacts folder."""

import json
from pathlib import Path

import duckdb
import pandas as pd

from grocery.features.warehouse.domain.datasets import BUILTIN
from grocery.features.warehouse.infrastructure.duck import Warehouse, literal
from grocery.shared.errors import NotFoundError, NotReadyError

UPLOAD_PREFIX = "upload_"


class DatasetStore:
    def __init__(self, artifacts_dir: Path, **engine_limits) -> None:
        """``engine_limits`` (memory_limit, threads) apply to every dataset opened."""
        self._engine_limits = engine_limits
        self.marts_dir = Path(artifacts_dir) / "marts"
        self.uploads_dir = Path(artifacts_dir) / "uploads"

    # --- built-in datasets (written by the pipeline) ------------------------
    def write(self, frames: dict[str, pd.DataFrame]) -> dict[str, int]:
        self.marts_dir.mkdir(parents=True, exist_ok=True)
        counts = {}
        with duckdb.connect(":memory:") as conn:
            for name, frame in frames.items():
                target = self.marts_dir / f"{name}.parquet"
                partial = target.with_suffix(".tmp")
                conn.register("frame", frame)
                conn.execute(
                    f"COPY (SELECT * FROM frame) TO {literal(str(partial))} "
                    "(FORMAT parquet, COMPRESSION zstd)"
                )
                conn.unregister("frame")
                partial.replace(target)  # readers never see a half-written file
                counts[name] = len(frame)
        return counts

    def builtin_files(self) -> dict[str, Path]:
        return {
            d.key: path
            for d in BUILTIN
            if (path := self.marts_dir / f"{d.key}.parquet").exists()
        }

    def ready(self) -> bool:
        return len(self.builtin_files()) == len(BUILTIN)

    # --- uploaded datasets ---------------------------------------------------
    def upload_paths(self, key: str) -> tuple[Path, Path]:
        return self.uploads_dir / f"{key}.parquet", self.uploads_dir / f"{key}.json"

    def uploads(self) -> list[dict]:
        if not self.uploads_dir.exists():
            return []
        found = [json.loads(p.read_text()) for p in self.uploads_dir.glob("*.json")]
        return sorted(found, key=lambda u: u["created_at"], reverse=True)

    def delete_upload(self, key: str) -> None:
        if key not in {u["key"] for u in self.uploads()}:
            raise NotFoundError("No uploaded dataset with that name")
        for path in self.upload_paths(key):
            path.unlink(missing_ok=True)

    # --- reading -------------------------------------------------------------
    def open(self, key: str = "sales_lines", **limits) -> Warehouse:
        if key.startswith(UPLOAD_PREFIX):
            if key not in {u["key"] for u in self.uploads()}:
                raise NotFoundError("No uploaded dataset with that name")
            return Warehouse(
                {key: self.upload_paths(key)[0]}, key, **self._engine_limits, **limits
            )
        files = self.builtin_files()
        if not self.ready():
            raise NotReadyError("The analysis datasets are missing. Run the pipeline first.")
        if key not in files:
            raise NotFoundError(f"Unknown dataset '{key}'")
        return Warehouse(files, key, **self._engine_limits, **limits)
