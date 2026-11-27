import numpy as np
import pandas as pd

from grocery.features.offers.domain.policy import discount_tiers
from grocery.features.segmentation.domain.naming import name_clusters


def test_cluster_names_follow_the_strongest_trait_and_are_unique():
    columns = ["cat_Plant-based", "promo_share", "premium_share", "visits_per_week"]
    centers = np.array(
        [
            [2.5, 0.1, -0.2, 0.0],   # plant-based stands out
            [-0.3, 1.8, -0.9, 0.2],  # promotions stand out
            [-0.3, 1.2, 2.0, 0.1],   # premium stands out more than promotions
            [0.0, 0.0, 0.0, 0.1],    # nothing stands out
        ]
    )  # fmt: skip
    names = [name_clusters(centers, columns)[k][0] for k in range(4)]
    assert names[:3] == ["Plant-based shoppers", "Deal hunters", "Premium foodies"]
    assert names[3].startswith("Mainstream")
    assert len(set(names)) == 4


def test_discount_depth_follows_price_sensitivity():
    tiers = discount_tiers(pd.Series([0.05, 0.10, 0.20, 0.30, 0.40, 0.50]))
    assert tiers.tolist() == [0.10, 0.10, 0.15, 0.15, 0.20, 0.20]


def test_every_customer_gets_exactly_one_segment(pipeline_run):
    engine = pipeline_run["engine"]
    features = pd.read_sql("select customer_id, segment_id from customer_features", engine)
    segments = pd.read_sql("select id, size, share from segments", engine)
    assert features["customer_id"].is_unique
    assert segments["size"].sum() == len(features)
    assert abs(segments["share"].sum() - 1) < 1e-9
    assert set(features["segment_id"]) == set(segments["id"])


def test_segments_match_the_hidden_customer_types(pipeline_run):
    # 0 = random grouping, 1 = perfect. Small test data is noisier than the full run.
    assert pipeline_run["reports"]["segmentation"]["adjusted_rand_index"] > 0.4


def test_offer_rules(pipeline_run):
    engine = pipeline_run["engine"]
    offers = pd.read_sql(
        """select o.*, p.base_price, p.unit_cost, c.home_store_id
           from offers o join products p on p.id = o.product_id
           join customers c on c.id = o.customer_id""",
        engine,
    )
    per_customer = offers.groupby("customer_id")
    assert per_customer.size().max() <= 3
    # Ranks are 1..n without gaps and no product is offered twice to one person.
    assert (per_customer["rank"].max() == per_customer.size()).all()
    assert not offers.duplicated(["customer_id", "product_id"]).any()
    assert set(offers["offer_type"]) <= {"cross_sell", "lapsed_favourite", "win_back"}
    assert offers["discount"].between(0.05, 0.25).all()

    # Margin guard: price after discount covers cost + 5% (or discount is at the floor).
    covered = offers["base_price"] * (1 - offers["discount"]) >= offers["unit_cost"] * 1.05 - 1e-9
    assert (covered | (offers["discount"] <= 0.05)).all()

    # Never promote what is about to run out in the customer's own store.
    risky = pd.read_sql(
        "select store_id, product_id from inventory_risks where status = 'stockout_risk'", engine
    )
    clash = offers.merge(
        risky, left_on=["home_store_id", "product_id"], right_on=["store_id", "product_id"]
    )
    assert clash.empty


def test_win_back_goes_to_customers_who_stopped_visiting(pipeline_run):
    win_back = pd.read_sql(
        """select f.recency_weeks from offers o
           join customer_features f on f.customer_id = o.customer_id
           where o.offer_type = 'win_back'""",
        pipeline_run["engine"],
    )
    assert (win_back["recency_weeks"] >= 3).all()


def test_offer_ranking_beats_random(pipeline_run):
    evaluation = pipeline_run["reports"]["offers"]
    assert evaluation["hit_rate_model"] > evaluation["hit_rate_random"]
