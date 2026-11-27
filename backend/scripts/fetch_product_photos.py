"""Download one front photo per product from Open Food Facts (licensed CC BY-SA 3.0).

Matched by barcode. Photos are never taken from a retailer's website. Run it with the
API running; it writes frontend/public/products/<barcode>.jpg and a credit file.

    uv run python scripts/fetch_product_photos.py
"""

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8000/api/meta"
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never proxy localhost
OUT = Path(__file__).resolve().parents[2] / "frontend" / "public" / "products"
HEADERS = {"User-Agent": "educational-script/0.1"}
IMAGE_HOST = "images.openfoodfacts.org"
MAX_BYTES = 500_000


def read(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
        return r.read(MAX_BYTES + 1)


def photo_url(barcode: str) -> str | None:
    url = (
        f"https://world.openfoodfacts.org/api/v2/product/{urllib.parse.quote(barcode)}.json"
        "?fields=image_front_url"
    )
    for attempt in range(3):
        try:
            return json.loads(read(url)).get("product", {}).get("image_front_url")
        except OSError:
            time.sleep(3 * (attempt + 1))
    return None


def main() -> None:
    with LOCAL.open(API, timeout=60) as response:
        products = json.load(response)["products"]
    OUT.mkdir(parents=True, exist_ok=True)
    credits, total = [], 0
    for product in products:
        code = product["barcode"]
        if not code.isdigit():  # the barcode becomes a file name
            continue
        url = photo_url(code)
        time.sleep(0.7)  # be polite to a free service
        if not url or urllib.parse.urlparse(url).netloc != IMAGE_HOST:
            print(f"  no photo: {product['name']}")
            continue
        data = read(url)
        if len(data) > MAX_BYTES or not data.startswith(b"\xff\xd8\xff"):
            print(f"  not a small JPEG, skipped: {product['name']}")
            continue
        (OUT / f"{code}.jpg").write_bytes(data)
        total += len(data)
        credits.append(f"- {product['name']}: https://world.openfoodfacts.org/product/{code}")
    (OUT / "CREDITS.md").write_text(
        "# Product photos\n\n"
        "Photos by Open Food Facts contributors, licensed "
        "[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). "
        "Product names and packaging belong to their owners.\n\n" + "\n".join(credits) + "\n",
        encoding="utf-8",
    )
    print(f"{len(credits)} photos, {total / 1e6:.2f} MB, in {OUT}")


if __name__ == "__main__":
    main()
