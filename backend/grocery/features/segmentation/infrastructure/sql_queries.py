"""Adapter: answer segment questions with SQL."""

from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow
from grocery.features.offers.infrastructure.orm import OfferRow
from grocery.features.segmentation.infrastructure.orm import CustomerFeatureRow, SegmentRow
from grocery.shared.reports import load_report


class SqlSegmentQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    def segments(self) -> list[dict]:
        cf, offer = CustomerFeatureRow, OfferRow
        mix: dict[int, dict[str, int]] = defaultdict(dict)
        for segment_id, kind, n in self._db.execute(
            select(cf.segment_id, offer.offer_type, func.count())
            .join(offer, offer.customer_id == cf.customer_id)
            .group_by(cf.segment_id, offer.offer_type)
        ):
            mix[segment_id][kind] = n

        top: dict[int, list[str]] = defaultdict(list)
        for segment_id, product, _ in self._db.execute(
            select(cf.segment_id, ProductRow.name, func.count().label("n"))
            .join(offer, offer.customer_id == cf.customer_id)
            .join(ProductRow, ProductRow.id == offer.product_id)
            .group_by(cf.segment_id, ProductRow.name)
            .order_by(cf.segment_id, func.count().desc())
        ):
            if len(top[segment_id]) < 3:
                top[segment_id].append(product)

        return [
            {
                "id": seg.id, "name": seg.name, "description": seg.description, "size": seg.size,
                "share": seg.share, "profile": seg.profile, "offer_mix": mix[seg.id],
                "top_offered_products": top[seg.id],
            }
            for seg in self._db.scalars(select(SegmentRow).order_by(SegmentRow.id))
        ]  # fmt: skip

    def scatter(self, limit: int) -> list[dict]:
        cf = CustomerFeatureRow
        rows = self._db.execute(
            select(cf.customer_id, cf.segment_id, cf.pca_x, cf.pca_y)
            .order_by(cf.customer_id)
            .limit(limit)
        )
        return [{"customer_id": c, "segment_id": g, "x": x, "y": y} for c, g, x, y in rows]

    def report(self) -> dict:
        return load_report(self._db, "segmentation")
