"""Use case: build the store and product catalog of Albert Heijn from public data."""

from dataclasses import dataclass

import pandas as pd

from grocery.features.catalog.application.ports import OpenDataSource
from grocery.features.catalog.domain.assortment import choose_products, choose_stores


@dataclass(frozen=True)
class Catalog:
    stores: pd.DataFrame
    products: pd.DataFrame


class BuildCatalog:
    def __init__(self, source: OpenDataSource) -> None:
        self._source = source

    def execute(self) -> Catalog:
        stores = choose_stores(self._source.stores())
        products = choose_products(self._source.products(), self._source.prices())
        if not stores or not products:
            raise ValueError("Open data snapshots are empty. Refresh them (see open_data/README).")
        return Catalog(pd.DataFrame(stores), pd.DataFrame(products))
