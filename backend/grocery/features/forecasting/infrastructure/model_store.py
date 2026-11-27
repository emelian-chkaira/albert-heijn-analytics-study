"""Adapter: keep the trained model in a file (joblib)."""

from pathlib import Path

import joblib
import pandas as pd

from grocery.features.forecasting.application.ports import DemandModel
from grocery.shared.errors import NotReadyError


class JoblibModelStore:
    def __init__(self, folder: Path) -> None:
        self._path = folder / "forecast_model.joblib"
        self._cache: tuple[float, tuple[DemandModel, pd.DataFrame]] | None = None

    def save(self, model: DemandModel, serving_rows: pd.DataFrame) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": model, "serving": serving_rows}, self._path)

    def load(self) -> tuple[DemandModel, pd.DataFrame]:
        if not self._path.exists():
            raise NotReadyError("The forecast model has not been trained yet. Run the pipeline.")
        # Loading takes a moment, so keep the result until the file changes.
        modified = self._path.stat().st_mtime
        if self._cache is None or self._cache[0] != modified:
            bundle = joblib.load(self._path)
            self._cache = (modified, (bundle["model"], bundle["serving"]))
        return self._cache[1]
