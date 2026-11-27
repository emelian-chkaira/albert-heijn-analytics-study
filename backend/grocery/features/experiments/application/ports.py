"""Ports of the experiment planner."""

from typing import Protocol


class ShopperShares(Protocol):
    def weekly_shares(self) -> dict:
        """{weekly_shoppers, weeks, products: [{product_id, name, category, share}]}"""
        ...
