from pydantic import BaseModel, Field


class SqlIn(BaseModel):
    dataset: str = Field("sales_lines", max_length=40)
    sql: str = Field(min_length=1, max_length=5000)
