from __future__ import annotations

from validation_engine.models import DataAsset


def read_asset(spark, asset: DataAsset):
    if asset.query:
        return spark.sql(asset.query)
    if asset.table:
        table_name = f"{asset.database}.{asset.table}" if asset.database else asset.table
        return spark.table(table_name)
    if asset.path:
        return spark.read.format(asset.format).load(asset.path)
    raise ValueError(f"Data asset {asset.name} must define query, table, or path")

