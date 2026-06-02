"""
DBDE Framework — Pipeline Orchestrator
Provides reusable building blocks for Bronze → Silver → Gold medallion pipelines.
"""
from __future__ import annotations

from typing import Callable, Optional

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import (
    col,
    current_timestamp,
    input_file_name,
    lit,
    to_date,
)
from pyspark.sql.streaming import StreamingQuery

from framework.src.config import FrameworkConfig
from framework.src.logging import get_logger

logger = get_logger(__name__)


class PipelineOrchestrator:
    """
    Reusable orchestrator for medallion architecture pipelines.

    Example usage:
        config = FrameworkConfig.from_environment()
        orchestrator = PipelineOrchestrator(spark, config)

        # Bronze ingestion
        query = orchestrator.ingest_bronze(
            source_format="json",
            target_table="orders_raw",
            read_options={"cloudFiles.format": "json"}
        )

        # Silver transformation
        orchestrator.transform_silver(
            source_table="orders_raw",
            target_table="orders",
            transform_fn=my_transform,
            merge_keys=["order_id"]
        )
    """

    def __init__(self, spark: SparkSession, config: FrameworkConfig):
        self.spark = spark
        self.config = config

    # ── Bronze Layer ──────────────────────────────────────────────────────────

    def ingest_bronze(
        self,
        target_table: str,
        source_format: str = "json",
        source_path: Optional[str] = None,
        read_options: Optional[dict] = None,
        extra_columns: Optional[dict] = None,
        partition_by: Optional[list[str]] = None,
    ) -> StreamingQuery:
        """
        Stream data from cloud storage into a Bronze Delta table using Auto Loader.

        Args:
            target_table: Table name (without catalog/schema prefix)
            source_format: cloudFiles format (json, csv, parquet, avro, etc.)
            source_path: Override default source_path from config
            read_options: Additional cloudFiles options
            extra_columns: Dict of {col_name: Column_expression} to add
            partition_by: Partition columns (defaults to ["_ingested_date"])

        Returns:
            StreamingQuery handle
        """
        _source = source_path or self.config.source_path
        _target = self.config.full_table_name(target_table)
        _checkpoint = f"{self.config.checkpoint_path}/{target_table}"
        _schema_loc = f"{self.config.schema_location}/{target_table}"
        _partition = partition_by or ["_ingested_date"]

        options = {
            "cloudFiles.format": source_format,
            "cloudFiles.schemaLocation": _schema_loc,
            "cloudFiles.schemaEvolutionMode": "addNewColumns",
            "cloudFiles.inferColumnTypes": "true",
        }
        if read_options:
            options.update(read_options)

        logger.info(
            "bronze_ingest_start",
            target_table=_target,
            source_path=_source,
            format=source_format,
        )

        df = (
            self.spark.readStream.format("cloudFiles")
            .options(**options)
            .load(_source)
            .withColumn("_ingested_at", current_timestamp())
            .withColumn("_source_file", input_file_name())
            .withColumn("_ingested_date", to_date(col("_ingested_at")))
            .withColumn("_pipeline_version", lit(self.config.pipeline_version))
        )

        if extra_columns:
            for col_name, col_expr in extra_columns.items():
                df = df.withColumn(col_name, col_expr)

        query = (
            df.writeStream.format("delta")
            .outputMode("append")
            .partitionBy(*_partition)
            .option("checkpointLocation", _checkpoint)
            .option("mergeSchema", str(self.config.merge_schema).lower())
            .toTable(_target)
        )

        logger.info("bronze_ingest_started", target_table=_target, query_id=query.id)
        return query

    # ── Silver Layer ──────────────────────────────────────────────────────────

    def transform_silver(
        self,
        source_table: str,
        target_table: str,
        transform_fn: Callable[[DataFrame], DataFrame],
        merge_keys: list[str],
        partition_by: Optional[list[str]] = None,
    ) -> None:
        """
        Read from Bronze, apply transformation, upsert into Silver.

        Args:
            source_table: Bronze table name (without catalog/schema)
            target_table: Silver table name (without catalog/schema)
            transform_fn: Function that receives a DataFrame and returns cleaned DataFrame
            merge_keys: Columns used as merge key (must be unique in output)
            partition_by: Silver partition columns
        """
        _source = self.config.full_table_name(source_table)
        _target = self.config.full_table_name(target_table)
        _checkpoint = f"{self.config.checkpoint_path}/{target_table}_silver"

        logger.info("silver_transform_start", source=_source, target=_target)

        df_raw = self.spark.readStream.format("delta").table(_source)
        df_transformed = transform_fn(df_raw)
        df_clean = df_transformed.dropDuplicates(merge_keys)

        def _upsert_batch(batch_df: DataFrame, batch_id: int) -> None:
            upsert_to_delta(
                spark=self.spark,
                df=batch_df,
                target_table=_target,
                merge_keys=merge_keys,
            )
            logger.info(
                "silver_batch_written",
                batch_id=batch_id,
                target=_target,
                count=batch_df.count(),
            )

        (
            df_clean.writeStream.format("delta")
            .outputMode("update")
            .foreachBatch(_upsert_batch)
            .option("checkpointLocation", _checkpoint)
            .start()
        )

    # ── Gold Layer ────────────────────────────────────────────────────────────

    def publish_gold(
        self,
        source_table: str,
        target_table: str,
        aggregate_fn: Callable[[DataFrame], DataFrame],
        mode: str = "overwrite",
        partition_by: Optional[list[str]] = None,
    ) -> int:
        """
        Read from Silver, apply aggregations, write to Gold (batch).

        Args:
            source_table: Silver table name (without catalog/schema)
            target_table: Gold table name (without catalog/schema)
            aggregate_fn: Function that applies aggregations and returns the Gold DataFrame
            mode: Write mode (overwrite for full refresh, append for incremental)
            partition_by: Gold partition columns (optional)

        Returns:
            Row count written to Gold
        """
        _source = self.config.full_table_name(source_table)
        _target = self.config.full_table_name(target_table)

        logger.info("gold_publish_start", source=_source, target=_target)

        df_silver = self.spark.read.table(_source)
        df_gold = aggregate_fn(df_silver).withColumn("_updated_at", current_timestamp())

        writer = df_gold.write.format("delta").mode(mode)
        if partition_by:
            writer = writer.partitionBy(*partition_by)

        writer.option("overwriteSchema", str(self.config.merge_schema).lower()) \
              .saveAsTable(_target)

        count = df_gold.count()
        logger.info("gold_publish_done", target=_target, rows=count)
        return count


# ── Utility functions ──────────────────────────────────────────────────────────

def upsert_to_delta(
    spark: SparkSession,
    df: DataFrame,
    target_table: str,
    merge_keys: list[str],
) -> None:
    """
    Idempotent upsert (MERGE) into a Delta table.
    Creates the table from the DataFrame if it does not exist.
    """
    from delta.tables import DeltaTable

    if not DeltaTable.isDeltaTable(spark, target_table):
        df.write.format("delta").mode("overwrite").saveAsTable(target_table)
        return

    condition = " AND ".join(
        [f"target.{k} = source.{k}" for k in merge_keys]
    )

    (
        DeltaTable.forName(spark, target_table)
        .alias("target")
        .merge(df.alias("source"), condition)
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute()
    )


def scd2_merge(
    spark: SparkSession,
    df_new: DataFrame,
    target_table: str,
    key_col: str,
    tracked_cols: list[str],
    effective_from_col: str = "effective_from",
    effective_to_col: str = "effective_to",
    is_current_col: str = "is_current",
) -> None:
    """
    SCD Type 2 merge: closes old records and inserts new versions.
    """
    from delta.tables import DeltaTable

    delta_table = DeltaTable.forName(spark, target_table)

    change_condition = " OR ".join(
        [f"target.{c} != source.{c}" for c in tracked_cols]
    )

    # Close changed records
    delta_table.alias("target").merge(
        df_new.alias("source"),
        f"target.{key_col} = source.{key_col} AND target.{is_current_col} = true",
    ).whenMatchedUpdate(
        condition=change_condition,
        set={
            is_current_col: "false",
            effective_to_col: "current_timestamp()",
        },
    ).execute()

    # Insert new versions
    new_records = df_new.withColumn(effective_from_col, current_timestamp()) \
                        .withColumn(effective_to_col, lit(None).cast("timestamp")) \
                        .withColumn(is_current_col, lit(True))

    new_records.write.format("delta").mode("append").saveAsTable(target_table)
