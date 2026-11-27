from grocery.features.catalog.domain.assortment import (
    SLOTS,
    choose_products,
    choose_stores,
    real_prices,
)


def product(code, name, brand="Albert Heijn", tags=(), quantity="1 l"):
    return {"code": code, "product_name": name, "brands": [brand], "quantity": quantity,
            "categories_tags": list(tags), "labels_tags": [], "nutriscore_grade": "b"}  # fmt: skip


def test_real_price_is_the_median_and_ignores_discounts():
    rows = [
        {"code": "1", "price": 1.00, "currency": "EUR", "discounted": False},
        {"code": "1", "price": 1.20, "currency": "EUR", "discounted": False},
        {"code": "1", "price": 0.50, "currency": "EUR", "discounted": True,
         "price_without_discount": 1.10},
        {"code": "2", "price": 9.99, "currency": "USD", "discounted": False},
    ]  # fmt: skip
    assert real_prices(rows) == {"1": 1.10}


def test_a_product_with_a_real_price_wins_its_slot():
    rows = [
        product("1", "Halfvolle melk"),
        product("2", "Halfvolle melk houdbaar"),
    ]
    prices = [{"code": "2", "price": 1.75, "currency": "EUR", "discounted": False}]
    milk = [p for p in choose_products(rows, prices) if p["category"] == "Dairy & eggs"]
    assert [(p["barcode"], p["base_price"], p["price_source"]) for p in milk] == [
        ("2", 1.75, "open_prices")
    ]


def test_without_a_real_price_the_reference_price_is_used_and_flagged():
    [milk] = choose_products([product("1", "Halfvolle melk")], [])
    assert milk["price_source"] == "estimated"
    assert milk["base_price"] == next(s for s in SLOTS if s.key == "milk").reference_price
    assert milk["unit_cost"] < milk["base_price"]


def test_excluded_words_and_own_brand_lines():
    rows = [
        product("1", "Chocolademelk halfvolle melk"),  # excluded word "chocolade"
        product("2", "Tofu naturel", brand="AH Bio", tags=("en:tofu",)),
        product("3", "Penne", brand="AH Basic", tags=("en:penne",)),
    ]
    chosen = {p["name"]: p for p in choose_products(rows, [])}
    assert "Chocolademelk halfvolle melk" not in chosen
    assert chosen["Tofu naturel"]["tier"] == "premium"  # Bio line
    assert chosen["Penne"]["tier"] == "value"  # Basic line


def test_one_store_per_city_with_the_lowest_store_number():
    def store(number, city, osm):
        return {"osm_id": osm, "brand": "Albert Heijn", "store_number": number, "city": city,
                "street": "Dorpsstraat", "house_number": "1", "postcode": "1000AA",
                "lat": 52.0, "lon": 5.0}  # fmt: skip

    rows = [store("1500", "Utrecht", "node/1"), store("1078", "Utrecht", "node/2"),
            store("1001", "Amsterdam", "node/3"), store("9999", "Lelystad", "node/4")]  # fmt: skip
    stores = choose_stores(rows)
    assert [(s["city"], s["store_number"]) for s in stores] == [
        ("Amsterdam", "1001"),
        ("Utrecht", "1078"),
    ]
    assert abs(sum(s["customer_share"] for s in stores) - 1) < 1e-9


def test_the_committed_snapshots_fill_most_of_the_assortment(pipeline_run):
    run = pipeline_run["reports"]["run"]
    assert run["stores"] == 12
    assert run["products"] >= 45
    assert run["real_prices"] >= 10
