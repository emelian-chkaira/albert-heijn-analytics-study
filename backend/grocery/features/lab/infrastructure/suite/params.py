from grocery.features.lab.domain.registry import Param

CUSTOMER = Param("customer_column", "Customer", hint="customer|client|shopper")
DATE = Param("date_column", "Date", kind="date", hint="date|week|time")
VALUE = Param("value_column", "Value", kind="number", hint="revenue|spend|sales|amount")
ITEM = Param("item_column", "Item", hint="^product$|item|category|sku")
