"""Download public data about Albert Heijn and save it as snapshot files.

Three open sources, no account needed:

  * OpenStreetMap (Overpass API)   every Albert Heijn store in the Netherlands
  * Open Food Facts (search API)   products that volunteers recorded as sold at Albert Heijn
  * Open Prices (Open Food Facts)  shelf prices that volunteers photographed in Albert Heijn stores

The snapshots are saved in ``backend/open_data/``, so the application never needs
the internet at run time and every run sees the same data. Run this module again
only to refresh them:

    uv run python -m grocery.features.catalog.infrastructure.open_data_client
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SNAPSHOT_DIR = Path(__file__).resolve().parents[4] / "open_data"
USER_AGENT = "grocery-intelligence-portfolio/0.1 (educational project)"

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_QUERY = """
[out:json][timeout:90];
area["ISO3166-1"="NL"][admin_level=2]->.nl;
nwr["shop"="supermarket"]["brand"~"^Albert Heijn"](area.nl);
out center tags;
"""
OFF_SEARCH_URL = "https://search.openfoodfacts.org/search"
OFF_FIELDS = "code,product_name,brands,quantity,categories_tags,labels_tags,nutriscore_grade"
PRICES_URL = "https://prices.openfoodfacts.org/api/v1"


def _get_json(url: str, params: dict | None = None, data: dict | None = None) -> dict:
    if params:
        url += "?" + urllib.parse.urlencode(params)
    body = urllib.parse.urlencode(data).encode() if data else None
    request = urllib.request.Request(url, data=body, headers={"User-Agent": USER_AGENT})
    # Free public services are sometimes busy: try up to four times, waiting longer each time.
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == 3:
                raise
            print(f"  {error}; retrying in {10 * (attempt + 1)}s")
            time.sleep(10 * (attempt + 1))
    raise AssertionError("unreachable")


def fetch_stores() -> list[dict]:
    elements = _get_json(OVERPASS_URL, data={"data": OVERPASS_QUERY})["elements"]
    stores = []
    for el in elements:
        tags = el.get("tags", {})
        centre = el.get("center", el)  # ways and relations carry their position in "center"
        stores.append(
            {
                "osm_id": f"{el['type']}/{el['id']}",
                "brand": tags.get("brand"),
                "store_number": tags.get("ref"),
                "city": tags.get("addr:city"),
                "street": tags.get("addr:street"),
                "house_number": tags.get("addr:housenumber"),
                "postcode": tags.get("addr:postcode"),
                "lat": centre.get("lat"),
                "lon": centre.get("lon"),
            }
        )
    return sorted(stores, key=lambda s: s["osm_id"])


def fetch_products(page_size: int = 100) -> list[dict]:
    search = 'stores:"Albert Heijn"'
    products, page = [], 1
    while True:
        result = _get_json(
            OFF_SEARCH_URL,
            params={"q": search, "page_size": page_size, "page": page, "fields": OFF_FIELDS},
        )
        products += result["hits"]
        print(f"  products: page {page}/{result['page_count']}")
        if page >= result["page_count"]:
            break
        page += 1
        time.sleep(1)  # be polite to a free service
    return sorted(products, key=lambda p: p["code"])


def fetch_prices() -> list[dict]:
    locations, page = [], 1
    while True:
        result = _get_json(
            f"{PRICES_URL}/locations",
            params={"osm_name__like": "Albert Heijn", "size": 100, "page": page},
        )
        locations += [x for x in result["items"] if x.get("osm_address_country") == "Nederland"]
        if page >= result["pages"]:
            break
        page += 1

    prices = []
    for location in locations:
        page = 1
        while True:
            result = _get_json(
                f"{PRICES_URL}/prices",
                params={"location_id": location["id"], "size": 100, "page": page},
            )
            for item in result["items"]:
                prices.append(
                    {
                        "code": item.get("product_code"),
                        "price": item.get("price"),
                        "currency": item.get("currency"),
                        "date": item.get("date"),
                        "discounted": item.get("price_is_discounted"),
                        "price_without_discount": item.get("price_without_discount"),
                        "city": location.get("osm_address_city"),
                    }
                )
            if page >= result["pages"]:
                break
            page += 1
        time.sleep(0.5)
    print(f"  prices: {len(prices)} from {len(locations)} stores")
    return sorted(prices, key=lambda p: (p["code"] or "", p["date"] or ""))


def refresh_snapshots() -> None:
    SNAPSHOT_DIR.mkdir(exist_ok=True)
    for name, fetch in [("stores", fetch_stores), ("products", fetch_products),
                        ("prices", fetch_prices)]:  # fmt: skip
        print(f"Fetching {name}...")
        rows = fetch()
        path = SNAPSHOT_DIR / f"{name}.json"
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=0))
        print(f"  saved {len(rows)} rows to {path.name}")


if __name__ == "__main__":
    refresh_snapshots()
