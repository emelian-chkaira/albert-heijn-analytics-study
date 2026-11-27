"""Database tables of the catalog feature."""

from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import Base


class StoreRow(Base):
    __tablename__ = "stores"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    city: Mapped[str]
    street: Mapped[str]
    postcode: Mapped[str]
    store_number: Mapped[str]  # the retailer's own number for the store
    lat: Mapped[float]
    lon: Mapped[float]
    catchment: Mapped[str]  # metropolitan | student | family | regional (an assumption)


class ProductRow(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    barcode: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    brand: Mapped[str]
    quantity: Mapped[str]
    category: Mapped[str] = mapped_column(index=True)
    tier: Mapped[str]  # value | standard | premium
    base_price: Mapped[float]
    unit_cost: Mapped[float]
    price_source: Mapped[str]  # open_prices (real shelf price) | estimated
    nutriscore: Mapped[str]
