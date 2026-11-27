# Open data snapshots

Public data about Albert Heijn, downloaded once and kept here so the application
runs offline and every run sees the same data.

| File | Rows | Source | Licence |
|---|---|---|---|
| `stores.json` | 1,017 | [OpenStreetMap](https://www.openstreetmap.org/copyright) via the Overpass API: supermarkets in the Netherlands with brand "Albert Heijn" | ODbL, © OpenStreetMap contributors |
| `products.json` | 4,317 | [Open Food Facts](https://world.openfoodfacts.org): products recorded as sold at Albert Heijn | ODbL (database), DbCL (contents) |
| `prices.json` | 107 | [Open Prices](https://prices.openfoodfacts.org) by Open Food Facts: shelf prices recorded in Albert Heijn stores | ODbL |

Downloaded on 15 November 2026. The application uses one store per city of its branch plan (12 cities, see `BRANCH_PLAN` in `catalog/domain/assortment.py`) and 53 products chosen by rule from these files. To refresh:

```bash
uv run python -m grocery.features.catalog.infrastructure.open_data_client
```

The data is entered by volunteers. It is incomplete and can contain mistakes.
This project is an independent study project and is not affiliated with,
endorsed by or connected to Albert Heijn or Ahold Delhaize.
