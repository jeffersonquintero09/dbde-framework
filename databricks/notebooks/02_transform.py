# Databricks notebook source
# DBDE Framework — 02_transform.py
# Layer: Silver — Cleaning, Conforming, Deduplication
# SPEC: See openspec/changes/<change-id>/specs/<feature>.md

# ─── Widgets ──────────────────────────────────────────────────────────────────
dbutils.widgets.text("env", "dev", "Environment")
dbutils.widgets.text("catalog", "", "Catalog")
dbutils.widgets.text("bronze_schema", "bronze_sales", "Bronze schema")
dbutils.widgets.text("silver_schema", "silver_sales", "Silver schema")
dbutils.widgets.text("source_table", "orders_raw", "Bronze source table")
dbutils.widgets.text("target_table", "orders", "Silver target table")
dbutils.widgets.text("merge_keys", "order_id", "Comma-separated merge keys")
dbutils.widgets.text("pipeline_version", "1.0.0", "Pipeline version")

# ─── Imports ──────────────────────────────────────────────────────────────────
import sys
sys.path.insert(0, "/Workspace/dbde-framework")

from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    col, current_timestamp, lit, to_timestamp, trim, upper,
    when, regexp_replace
)
from pyspark.sql.types import DecimalType, StringType, TimestampType

from framework.src.config import FrameworkConfig
from framework.src.pipeline import PipelineOrchestrator, upsert_to_delta
from framework.src.quality import DataQualityRunner, QualityCheck, QualityAction, silver_standard_checks
from framework.src.logging import get_logger, pipeline_run

logger = get_logger("02_transform")

# ─── Configuration ────────────────────────────────────────────────────────────
env = dbutils.widgets.get("env")
catalog = dbutils.widgets.get("catalog") or f"main_{env}"
bronze_schema = dbutils.widgets.get("bronze_schema")
silver_schema = dbutils.widgets.get("silver_schema")
source_table = dbutils.widgets.get("source_table")
target_table = dbutils.widgets.get("target_table")
merge_keys = [k.strip() for k in dbutils.widgets.get("merge_keys").split(",")]
pipeline_version = dbutils.widgets.get("pipeline_version")

source_full = f"{catalog}.{bronze_schema}.{source_table}"
target_full = f"{catalog}.{silver_schema}.{target_table}"
quarantine_full = f"{catalog}.quarantine_{silver_schema.split('_', 1)[1]}.{target_table}_quarantine"

logger.info("notebook_start", notebook="02_transform",
            source=source_full, target=target_full, merge_keys=merge_keys)


# ─── Transformation function ──────────────────────────────────────────────────
# CUSTOMIZE THIS FUNCTION for your specific feature.
# This is a template that implements common cleaning operations.

def transform_orders(df: DataFrame) -> DataFrame:
    """
    Clean and conform raw orders from Bronze to Silver.
    SPEC: silver_standard - orders must have valid order_id, positive amount, valid status.
    """
    return (
        df
        # Type casting
        .withColumn("order_id", trim(col("order_id")).cast(StringType()))
        .withColumn("customer_id", trim(col("customer_id")).cast(StringType()))
        .withColumn("amount", col("amount").cast(DecimalType(18, 2)))
        .withColumn("order_date", to_timestamp(col("order_date"), "yyyy-MM-dd"))
        .withColumn("status", upper(trim(col("status"))))
        # Normalize status values
        .withColumn("status", when(col("status") == "CONFIRMED", "confirmed")
                               .when(col("status") == "PENDING", "pending")
                               .when(col("status") == "SHIPPED", "shipped")
                               .when(col("status") == "DELIVERED", "delivered")
                               .when(col("status") == "CANCELLED", "cancelled")
                               .otherwise(col("status")))
        # Audit columns
        .withColumn("_processed_at", current_timestamp())
        .withColumn("_pipeline_version", lit(pipeline_version))
        # Drop Bronze audit columns not needed in Silver
        .drop("_source_file", "_ingested_date")
    )


# ─── MLflow tracking ──────────────────────────────────────────────────────────
with pipeline_run(
    experiment_path=f"/dbde-framework/{silver_schema}",
    run_name=f"silver_transform_{target_table}",
    params={
        "catalog": catalog,
        "bronze_schema": bronze_schema,
        "silver_schema": silver_schema,
        "source_table": source_table,
        "target_table": target_table,
        "merge_keys": str(merge_keys),
    },
    tags={"layer": "silver", "notebook": "02_transform", "env": env}
) as run:

    # ─── Read from Bronze ──────────────────────────────────────────────────────
    df_bronze = spark.read.table(source_full)
    bronze_count = df_bronze.count()
    logger.info("bronze_read", source=source_full, rows=bronze_count)

    # ─── Apply transformation ─────────────────────────────────────────────────
    df_transformed = transform_orders(df_bronze)

    # ─── Quality checks ───────────────────────────────────────────────────────
    runner = DataQualityRunner(spark)
    checks = silver_standard_checks(
        key_column="order_id",
        amount_column="amount",
        date_column="order_date"
    )

    valid_df, report = runner.run(
        df=df_transformed,
        table_name=target_full,
        checks=checks,
        quarantine_table=quarantine_full,
    )

    if not report.passed:
        raise RuntimeError(f"Silver quality checks failed: {report.failed_checks}")

    # ─── Upsert to Silver ─────────────────────────────────────────────────────
    upsert_to_delta(
        spark=spark,
        df=valid_df,
        target_table=target_full,
        merge_keys=merge_keys,
    )

    silver_count = spark.read.table(target_full).count()

    # ─── Metrics ──────────────────────────────────────────────────────────────
    run.log_metric("rows_from_bronze", bronze_count)
    run.log_metric("rows_quarantined", report.quarantine_rows)
    run.log_metric("rows_in_silver", silver_count)
    run.log_metric("quality_score", report.quality_score)
    run.set_tag("quality_status", "passed")

    logger.info("transform_complete",
                source=source_full, target=target_full,
                bronze_rows=bronze_count,
                silver_rows=silver_count,
                quarantined=report.quarantine_rows)

# ─── Display results ──────────────────────────────────────────────────────────
print(f"\n{'='*60}")
print(f"Silver transformation complete: {target_full}")
print(f"Bronze rows read: {bronze_count:,}")
print(f"Silver rows (total): {silver_count:,}")
print(f"Quarantined: {report.quarantine_rows:,}")
print(f"Quality score: {report.quality_score:.4f}")
print(f"{'='*60}")
