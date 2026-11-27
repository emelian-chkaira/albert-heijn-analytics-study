"""Turn a branch's numbers into plain-language findings (pure Python).

Every finding compares the branch with the rest of the network, because a number
alone ("basket EUR 11.20") says nothing until you know what is normal.
"""

OVER, UNDER = 125, 80  # index above / below which a difference is worth mentioning
MIN_SHARE = 0.03  # ignore categories and segments smaller than this


def index(value: float, network: float) -> int:
    """100 = same as the network; 150 = one and a half times as much."""
    return round(100 * value / network) if network else 100


def branch_insights(
    branch: dict,
    network: dict,
    categories: list[dict],  # name, share, network_share, index
    segments: list[dict],  # name, share, network_share, index
    stockouts: list[str],  # product names, most urgent first
    overstocks: list[str],
) -> list[str]:
    found: list[str] = []

    spend = branch["spend_index"]
    if spend >= OVER or spend <= UNDER:
        word = "above" if spend >= 100 else "below"
        found.append(
            f"Revenue per customer is {abs(spend - 100)}% {word} the network average "
            f"(EUR {branch['revenue_per_customer']:.2f} a month against "
            f"EUR {network['revenue_per_customer']:.2f})."
        )

    growth, network_growth = branch["growth"], network["growth"]
    if abs(growth - network_growth) >= 0.03:
        word = "ahead of" if growth > network_growth else "behind"
        found.append(
            f"Revenue changed {growth:+.1%} over the last 4 weeks, {word} the network "
            f"({network_growth:+.1%})."
        )

    strong = [c for c in categories if c["share"] >= MIN_SHARE and c["index"] >= OVER]
    weak = [c for c in categories if c["network_share"] >= MIN_SHARE and c["index"] <= UNDER]
    if strong:
        top = max(strong, key=lambda c: c["index"])
        found.append(
            f"{top['name']} is the standout category: {top['share']:.0%} of sales against "
            f"{top['network_share']:.0%} in the network (index {top['index']})."
        )
    if weak:
        low = min(weak, key=lambda c: c["index"])
        found.append(
            f"{low['name']} under-performs: {low['share']:.0%} of sales against "
            f"{low['network_share']:.0%} in the network (index {low['index']}). "
            "Check range and shelf space before blaming demand."
        )

    leaders = [s for s in segments if s["share"] >= MIN_SHARE and s["index"] >= OVER]
    if leaders:
        top = max(leaders, key=lambda s: s["index"])
        found.append(
            f"{top['name']} are over-represented here ({top['share']:.0%} of customers "
            f"against {top['network_share']:.0%}): tailor local promotions to them."
        )

    if stockouts:
        found.append(
            f"{len(stockouts)} products are likely to run out within 2 weeks, starting with "
            f"{', '.join(stockouts[:3])}."
        )
    if overstocks:
        found.append(
            f"{len(overstocks)} products hold more than 6 weeks of stock, for example "
            f"{', '.join(overstocks[:3])}: candidates for the flyer or a local offer."
        )
    return found or ["This branch performs close to the network average on every measure."]
