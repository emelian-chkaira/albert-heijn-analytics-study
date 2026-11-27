"""The assortment plan: which products and stores the application works with.

Open Food Facts lists thousands of products sold at Albert Heijn, of very mixed
quality. A retailer's category manager would not analyse all of them at once;
they define an assortment. This module does the same with rules:

  * a list of SLOTS ("we want one semi-skimmed milk, one wholemeal bread, ...");
  * for each slot, the best matching real product is chosen from the open data;
  * its price is the real shelf price when volunteers recorded one, otherwise
    the reference price of the slot (flagged as "estimated").

Everything here is pure Python: no files, no database, no network. Give it the
raw rows and it returns the catalog. That makes the rules easy to test.
"""

from dataclasses import dataclass
from statistics import median

CATEGORIES = [
    "Produce", "Dairy & eggs", "Bakery", "Meat & fish", "Plant-based",
    "Pantry", "Breakfast", "Snacks", "Beverages", "Ready meals",
]  # fmt: skip

# Share of the shelf price that is cost; the rest is gross margin.
COST_SHARE = {
    "Produce": 0.68, "Dairy & eggs": 0.72, "Bakery": 0.55, "Meat & fish": 0.74,
    "Plant-based": 0.60, "Pantry": 0.66, "Breakfast": 0.62, "Snacks": 0.58,
    "Beverages": 0.62, "Ready meals": 0.64,
}  # fmt: skip

# The branch network: one real store per city, chosen from OpenStreetMap.
# (OSM city name, name shown in the app, share of customers, catchment type).
# Shares are rough relative city sizes. The catchment type is an assumption about
# who lives around the store; the simulation uses it to make branches differ.
BRANCH_PLAN = [
    ("Amsterdam", "Amsterdam", 0.16, "metropolitan"),
    ("Rotterdam", "Rotterdam", 0.13, "metropolitan"),
    ("'s-Gravenhage", "Den Haag", 0.11, "metropolitan"),
    ("Utrecht", "Utrecht", 0.11, "metropolitan"),
    ("Eindhoven", "Eindhoven", 0.08, "regional"),
    ("Groningen", "Groningen", 0.07, "student"),
    ("Nijmegen", "Nijmegen", 0.06, "student"),
    ("Maastricht", "Maastricht", 0.06, "student"),
    ("Almere", "Almere", 0.06, "family"),
    ("Breda", "Breda", 0.06, "family"),
    ("Tilburg", "Tilburg", 0.03, "regional"),
    ("Arnhem", "Arnhem", 0.03, "regional"),
]  # fmt: skip


@dataclass(frozen=True)
class Slot:
    """One place in the assortment and how to recognise a product that fills it."""

    key: str
    category: str
    reference_price: float  # used only when no real price was recorded
    popularity: float  # relative base demand
    tags: tuple[str, ...] = ()  # Open Food Facts category tags, any of
    words: tuple[str, ...] = ()  # Dutch words in the product name, any of
    exclude: tuple[str, ...] = ()  # words that disqualify a product
    tier: str = "standard"  # value | standard | premium
    season: str | None = None  # summer | winter | holiday


SLOTS = [
    # --- Produce
    Slot("bananas", "Produce", 1.49, 1.6, tags=("en:bananas",), words=("bananen",)),
    Slot("tomatoes", "Produce", 2.29, 1.2, tags=("en:tomatoes",), words=("tomaten",),
         exclude=("saus", "puree", "soep", "ketchup", "blok", "gepeld"), season="summer"),
    Slot("strawberries", "Produce", 3.49, 0.9, tags=("en:strawberries",), words=("aardbeien",),
         exclude=("jam", "yoghurt", "kwark", "sap", "ijs"), season="summer"),
    Slot("avocado", "Produce", 2.49, 0.7, tags=("en:avocados",), words=("avocado",),
         exclude=("guacamole", "olie", "dip")),
    Slot("mushrooms", "Produce", 1.99, 0.8, tags=("en:mushrooms",),
         words=("champignons", "paddenstoelen"), exclude=("soep", "saus")),
    Slot("kale", "Produce", 1.69, 0.6, words=("boerenkool",), exclude=("stamppot",),
         season="winter"),
    Slot("salad", "Produce", 1.79, 0.9, tags=("en:lettuces",),
         words=("sla", "romaine", "rucola"), exclude=("saus", "dressing", "salade")),
    # --- Dairy & eggs
    Slot("milk", "Dairy & eggs", 1.19, 1.8, tags=("en:semi-skimmed-milks",),
         words=("halfvolle melk",), exclude=("chocolade", "poeder"), tier="value"),
    Slot("cheese", "Dairy & eggs", 4.99, 1.3, tags=("en:goudas",), words=("jong belegen",),
         exclude=("geraspt", "blokjes")),
    Slot("yoghurt", "Dairy & eggs", 1.69, 1.0, words=("halfvolle yoghurt", "volle yoghurt"),
         exclude=("griekse", "drink")),
    Slot("greek_yoghurt", "Dairy & eggs", 2.49, 0.8, tags=("en:greek-style-yogurts",),
         words=("griekse yoghurt",)),
    Slot("eggs", "Dairy & eggs", 3.79, 0.9, tags=("en:eggs",), words=("eieren",),
         exclude=("salade", "pasta", "koek")),
    Slot("butter", "Dairy & eggs", 2.59, 0.7, tags=("en:butters",), words=("roomboter",),
         exclude=("koek", "croissant", "pinda", "amandel")),
    # --- Bakery
    Slot("bread", "Bakery", 2.19, 1.7, tags=("en:wholemeal-breads",), words=("volkoren",),
         exclude=("pasta", "cracker", "wrap", "biscuit", "beschuit", "haver")),
    Slot("croissants", "Bakery", 2.29, 0.9, tags=("en:croissants",), words=("croissant",)),
    Slot("rolls", "Bakery", 1.59, 0.9, words=("puntjes", "bollen", "pistolet")),
    Slot("crackers", "Bakery", 1.75, 0.7, tags=("en:crispbreads",),
         words=("knäckebröd", "crackers")),
    # --- Meat & fish
    Slot("chicken", "Meat & fish", 6.49, 1.2, tags=("en:chicken-breasts",),
         words=("kipfilet",), exclude=("salade", "plakken", "rookvlees", "spread")),
    Slot("mince", "Meat & fish", 4.99, 1.0, tags=("en:ground-beef", "en:minced-meats"),
         words=("gehakt",), exclude=("vega", "vegetarisch", "bal")),
    Slot("salmon", "Meat & fish", 5.99, 0.6, tags=("en:smoked-salmons",),
         words=("gerookte zalm",), exclude=("salade", "spread"), tier="premium", season="holiday"),
    Slot("sausage", "Meat & fish", 4.49, 0.7, words=("braadworst", "barbecueworst"),
         exclude=("vega", "vegetarisch"), season="summer"),
    Slot("ham", "Meat & fish", 2.49, 0.9, tags=("en:hams",), words=("achterham", "ham"),
         exclude=("burger", "salade", "pizza", "kaas")),
    # --- Plant-based
    Slot("oat_drink", "Plant-based", 1.99, 0.7, tags=("en:oat-based-drinks",),
         words=("haverdrink", "oat drink")),
    Slot("tofu", "Plant-based", 2.19, 0.5, tags=("en:tofu",), words=("tofu",)),
    Slot("veggie_burger", "Plant-based", 3.29, 0.6, tags=("en:veggie-burgers",),
         words=("vegetarische burger", "vegan burger", "groenteburger")),
    Slot("hummus", "Plant-based", 1.89, 0.7, tags=("en:hummus",), words=("hummus", "houmous")),
    Slot("veggie_mince", "Plant-based", 2.99, 0.5,
         words=("vegetarisch gehakt", "vegan gehakt", "rulstukjes", "kipstuckjes")),
    # --- Pantry
    Slot("pasta", "Pantry", 0.99, 1.4, tags=("en:penne", "en:spaghetti"),
         words=("penne", "spaghetti"), exclude=("saus", "salade", "maaltijd", "bolognese"),
         tier="value"),
    Slot("rice", "Pantry", 1.79, 1.0, tags=("en:rices",), words=("rijst",),
         exclude=("wafel", "pap", "drink", "maaltijd", "nasi", "cracker"), tier="value"),
    Slot("tomato_sauce", "Pantry", 1.49, 1.1, tags=("en:tomato-sauces",),
         words=("pastasaus", "tomatensaus"), tier="value"),
    Slot("olive_oil", "Pantry", 6.99, 0.5, tags=("en:olive-oils",), words=("olijfolie",),
         exclude=("tonijn", "sardines", "mayonaise", "tapenade"), tier="premium"),
    Slot("peanut_butter", "Pantry", 2.79, 0.8, tags=("en:peanut-butters",),
         words=("pindakaas",), exclude=("koek", "reep")),
    Slot("soup", "Pantry", 2.19, 0.7, tags=("en:soups",), words=("soep",),
         exclude=("groente voor", "ballen", "stengels", "gazpacho"), season="winter"),
    # --- Breakfast
    Slot("muesli", "Breakfast", 2.79, 0.8, tags=("en:mueslis",), words=("muesli",),
         exclude=("reep", "bol", "brood", "koek")),
    Slot("oats", "Breakfast", 0.79, 0.8, tags=("en:rolled-oats",), words=("havervlokken",),
         tier="value"),
    Slot("granola", "Breakfast", 2.99, 0.6, words=("granola", "cruesli", "krokante"),
         exclude=("reep",)),
    Slot("sprinkles", "Breakfast", 1.99, 0.7, words=("hagelslag",)),
    Slot("jam", "Breakfast", 1.99, 0.6, tags=("en:jams",), words=("jam",)),
    # --- Snacks
    Slot("crisps", "Snacks", 1.59, 1.2, tags=("en:crisps", "en:potato-crisps"),
         words=("chips",), exclude=("tortilla", "bananen", "groente", "mix"), tier="value"),
    Slot("dark_chocolate", "Snacks", 2.29, 0.9, tags=("en:dark-chocolates",),
         words=("pure chocolade",), exclude=("hagelslag", "pasta"), season="holiday"),
    Slot("nuts", "Snacks", 2.99, 0.7, words=("noten mix", "notenmix", "gemengde noten")),
    Slot("ice_cream", "Snacks", 3.99, 0.8, tags=("en:ice-creams",),
         words=("roomijs", "schepijs", "ijsjes"), season="summer"),
    Slot("biscuits", "Snacks", 1.49, 0.9, tags=("en:stroopwafels",),
         words=("stroopwafels", "koekjes")),
    # --- Beverages
    Slot("coffee", "Beverages", 5.49, 1.0, tags=("en:coffees",), words=("koffie",),
         exclude=("ijs", "melk", "yoghurt", "reep", "creamer")),
    Slot("orange_juice", "Beverages", 2.39, 1.0, tags=("en:orange-juices",),
         words=("sinaasappelsap",)),
    Slot("water", "Beverages", 0.89, 1.1, tags=("en:carbonated-waters", "en:mineral-waters"),
         words=("bronwater", "mineraalwater"), tier="value"),
    Slot("tea", "Beverages", 1.99, 0.7, tags=("en:teas",), words=("thee",), exclude=("ice",)),
    Slot("beer", "Beverages", 1.19, 0.6, tags=("en:beers",), words=("bier", "pils"),
         tier="premium", season="holiday"),
    # --- Ready meals
    Slot("pizza", "Ready meals", 3.49, 1.0, tags=("en:pizzas",), words=("pizza",),
         exclude=("saus", "deeg", "kruiden")),
    Slot("meal_salad", "Ready meals", 3.99, 0.8, tags=("en:prepared-salads",),
         words=("maaltijdsalade", "salade"), exclude=("saus", "dressing")),
    Slot("sandwich", "Ready meals", 3.79, 0.7, tags=("en:sandwiches",),
         words=("sandwich",), exclude=("spread", "saus")),
    Slot("fresh_meal", "Ready meals", 4.99, 0.9,
         words=("lasagne", "nasi", "bami", "stamppot", "curry"),
         exclude=("kruiden", "mix", "saus")),
    Slot("wrap_meal", "Ready meals", 3.49, 0.6, words=("wrap", "pasta salade", "noodles"),
         exclude=("tortilla wraps", "volkoren wraps")),
]  # fmt: skip


def _is_own_brand(brands: list[str]) -> bool:
    return any(b.lower().startswith(("albert heijn", "ah")) for b in brands)


def _tier(brands: list[str], labels: list[str], slot: Slot) -> str:
    """Albert Heijn's own lines tell the tier: Basic = value, Bio / Excellent = premium."""
    text = " ".join(brands).lower()
    if "basic" in text:
        return "value"
    if "excellent" in text or "bio" in text or "en:organic" in labels:
        return "premium"
    return slot.tier


def _matches(product: dict, slot: Slot) -> bool:
    name = product["product_name"].lower()
    if any(word in name for word in slot.exclude):
        return False
    tags = product.get("categories_tags") or []
    return any(tag in tags for tag in slot.tags) or any(word in name for word in slot.words)


def real_prices(price_rows: list[dict]) -> dict[str, float]:
    """Median recorded shelf price per barcode, ignoring discounted observations."""
    by_code: dict[str, list[float]] = {}
    for row in price_rows:
        if row.get("code") and row.get("price") and row.get("currency") == "EUR":
            full = row.get("price_without_discount") if row.get("discounted") else row["price"]
            if full:
                by_code.setdefault(row["code"], []).append(float(full))
    return {code: round(median(values), 2) for code, values in by_code.items()}


def choose_products(product_rows: list[dict], price_rows: list[dict]) -> list[dict]:
    """Fill every slot with the best real product. One product fills one slot only."""
    prices = real_prices(price_rows)
    usable = [
        p for p in product_rows if p.get("product_name") and 3 <= len(p["product_name"]) <= 45
    ]
    taken: set[str] = set()
    names: set[str] = set()
    catalog = []
    for slot in SLOTS:

        def quality(product: dict) -> tuple:
            brands = product.get("brands") or []
            return (
                product["code"] in prices,  # a real price beats everything
                _is_own_brand(brands),
                bool(product.get("quantity")),
                product.get("nutriscore_grade") in list("abcde"),
                -len(product["product_name"]),
                product["code"],  # final tie-break keeps the choice stable
            )

        candidates = [
            p for p in usable
            if p["code"] not in taken
            and p["product_name"].strip().lower() not in names  # product names must be unique
            and _matches(p, slot)
        ]  # fmt: skip
        if not candidates:
            continue  # nothing suitable in the open data: the slot stays empty
        best = max(candidates, key=quality)
        taken.add(best["code"])
        names.add(best["product_name"].strip().lower())
        brands = best.get("brands") or []
        price = prices.get(best["code"], slot.reference_price)
        catalog.append(
            {
                "id": len(catalog) + 1,
                "barcode": best["code"],
                "name": best["product_name"].strip().capitalize(),
                "brand": brands[0] if brands else "Unknown",
                "quantity": best.get("quantity") or "",
                "category": slot.category,
                "tier": _tier(brands, best.get("labels_tags") or [], slot),
                "season": slot.season,
                "popularity": slot.popularity,
                "base_price": price,
                "unit_cost": round(price * COST_SHARE[slot.category], 2),
                "price_source": "open_prices" if best["code"] in prices else "estimated",
                "nutriscore": (best.get("nutriscore_grade") or "").upper()
                if best.get("nutriscore_grade") in list("abcde")
                else "",
            }
        )
    return catalog


def choose_stores(store_rows: list[dict]) -> list[dict]:
    """One real store per city of the branch plan. Stores with an official number come first."""
    stores = []
    for osm_city, city, share, catchment in BRANCH_PLAN:
        candidates = [s for s in store_rows if s.get("city") == osm_city and s.get("street")]
        if not candidates:
            continue  # no mapped store in that city
        best = min(
            candidates,
            key=lambda s: (
                not (s.get("store_number") or "").isdigit(),
                int(s["store_number"]) if (s.get("store_number") or "").isdigit() else 0,
                s["osm_id"],
            ),
        )
        stores.append(
            {
                "id": len(stores) + 1,
                "name": f"Albert Heijn {best['street']}",
                "city": city,
                "street": f"{best['street']} {best.get('house_number') or ''}".strip(),
                "postcode": best.get("postcode") or "",
                "store_number": best.get("store_number") or "",
                "lat": best["lat"],
                "lon": best["lon"],
                "customer_share": share,
                "catchment": catchment,
            }
        )
    total = sum(s["customer_share"] for s in stores)
    for s in stores:
        s["customer_share"] = s["customer_share"] / total
    return stores
