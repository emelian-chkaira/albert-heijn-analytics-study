"""Describe every column of a dataset: type, gaps, range and common values."""

from grocery.features.warehouse.infrastructure.duck import Warehouse

EXACT_LIMIT = 2_000_000


def profile(db: Warehouse) -> dict:
    rows = int(db.fetch("SELECT count(*) AS n FROM data")["n"][0])
    distinct = "count(DISTINCT {})" if rows <= EXACT_LIMIT else "approx_count_distinct({})"
    columns = []
    for name, kind in db.schema.items():
        column = db.column(name)
        base = db.fetch(
            f"SELECT count(*) - count({column}) AS missing, "
            f"{distinct.format(column)} AS uniques FROM data"
        ).iloc[0]
        unique = int(base["uniques"])
        if kind == "text" and unique <= max(60, rows * 0.05):
            kind = "category"
        info: dict = {"name": name, "kind": kind, "missing": int(base["missing"]), "unique": unique}
        if info["missing"] < rows:
            if kind == "number":
                stats = db.fetch(
                    f"SELECT min({column})::DOUBLE AS lo, max({column})::DOUBLE AS hi, "
                    f"avg({column})::DOUBLE AS mean, sum({column})::DOUBLE AS total FROM data"
                ).iloc[0]
                info.update(
                    min=float(stats["lo"]), max=float(stats["hi"]),
                    mean=float(stats["mean"]), sum=float(stats["total"]),
                )
            elif kind == "date":
                span = db.fetch(f"SELECT min({column}) AS lo, max({column}) AS hi FROM data")
                info.update(min=str(span["lo"][0])[:10], max=str(span["hi"][0])[:10])
            elif kind in ("category", "boolean"):
                top = db.fetch(
                    f"SELECT CAST({column} AS VARCHAR) AS v, count(*) AS n FROM data "
                    f"WHERE {column} IS NOT NULL GROUP BY 1 ORDER BY n DESC, v LIMIT 5"
                )
                info["top"] = {r.v: int(r.n) for r in top.itertuples()}
        columns.append(info)
    return {"rows": rows, "columns": columns}
