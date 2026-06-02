# Databricks notebook source
# DBDE Framework — DLT Pipeline: orders_dlt.py
# Full Medallion pipeline using Delta Live Tables
# Deploy via: databricks bundle deploy (see databricks/bundles/databricks.yml)

import dlt
from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    col, current_timestamp, lit, to_timestamp, trim, upper,
    when, date_trunc, sum as spark_sum, count, countDistinct, avg
)
from pyspark.sql.types import DecimalType, StringType

# ─── Configuration (injected via DLT pipeline settings) ──────────────────────
CATALOG = spark.conf.get("pipeline.catalog", "main_dev")
SCHEMA_BRONZE = spark.conf.get("pipeline.schema_bronze", "bronze_sales")
SCHEMA_SILVER = spark.conf.get("pipeline.schema_silver", "silver_sales")
SCHEMA_GOLD = spark.conf.get("pipeline.schema_gold", "gold_sales")
SOURCE_PATH = spark.conf.get("pipeline.source_path", "/Volumes/main_dev/raw/orders/")
SOURCE_FORMAT = spark.conf.get("pipeline.source_format", "json")
PIPELINE_VERSION = spark.conf.get("pipeline.version", "1.0.0")


# ══════════════════════════════════════════════════════════════════════════════
# BRONZE LAYER — Raw ingestion via Auto Loader
# ══════════════════════════════════════════════════════════════════════════════

@dlt.table(
    name="orders_raw",
    comment=(
        "Bronze: raw orders ingested from source system via Auto Loader. "
        "Append-only, no transformations. "
        f"Source path: {SOURCE_PATH}"
    ),
    table_properties={
        "quality": "bronze",
        "pipelines.autoOptimize.zOrderCols": "_ingested_at",
        "delta.enableChangeDataFeed": "true",
    },
    partition_cols=["_ingested_date"],
)
@dlt.expect("valid_payload", "order_id IS NOT NULL", on_violation="drop")
def orders_raw() -> DataFrame:
    """Ingest raw order events from cloud storage."""
    return (
        spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", SOURCE_FORMAT)
        .option("cloudFiles.schemaLocation", f"/dbde/schema/{CATALOG}/orders_raw")
        .option("cloudFiles.inferColumnTypes", "true")
        .option("cloudFiles.maxFilesPerTrigger", "1000")
        .load(SOURCE_PATH)
        .withColumn("_ingested_at", current_timestamp())
        .withColumn("_ingested_date", col("_ingested_at").cast("date"))
        .withColumn("_source_file", col("_metadata.file_path"))
        .withColumn("_pipeline_version", lit(PIPELINE_VERSION))
    )


# ══════════════════════════════════════════════════════════════════════════════
# SILVER LAYER — Cleaned, deduplicated, conformed
# ══════════════════════════════════════════════════════════════════════════════

@dlt.table(
    name="orders",
    comment=(
        "Silver: cleaned and conformed orders. "
        "Idempotent merge on order_id. "
        "Source: orders_raw. "
        "Consumers: Gold aggregations, BI tools, data analysts."
    ),
    table_properties={
        "quality": "silver",
        "pipelines.autoOptimize.zOrderCols": "order_id",
        "delta.enableChangeDataFeed": "true",
    },
    partition_cols=["order_date"],
)
@dlt.expect_or_drop("valid_order_id", "order_id IS NOT NULL AND length(trim(order_id)) > 0")
@dlt.expect_or_drop("valid_customer_id", "customer_id IS NOT NULL")
@dlt.expect_or_drop("positive_amount", "amount > 0")
@dlt.expect_or_warn("valid_status", "status IN ('pending','confirmed','shipped','delivered','cancelled')")
@dlt.expect_or_warn("valid_order_date", "order_date IS NOT NULL AND order_date <= current_date()")
def orders() -> DataFrame:
    """Clean and conform raw orders into Silver."""
    return (
        dlt.read_stream("orders_raw")
        .withColumn("order_id", trim(col("order_id")).cast(StringType()))
        .withColumn("customer_id", trim(col("customer_id")).cast(StringType()))
        .withColumn("amount", col("amount").cast(DecimalType(18, 2)))
        .withColumn("order_date", to_timestamp(col("order_date"), "yyyy-MM-dd").cast("date"))
        .withColumn("status", upper(trim(col("status"))))
        .withColumn("status",
            when(col("status") == "CONFIRMED", "confirmed")
            .when(col("status") == "PENDING", "pending")
            .when(col("status") == "SHIPPED", "shipped")
            .when(col("status") == "DELIVERED", "delivered")
            .when(col("status") == "CANCELLED", "cancelled")
            .otherwise(col("status"))
        )
        .withColumn("_processed_at", current_timestamp())
        .withColumn("_pipeline_version", lit(PIPELINE_VERSION))
        .drop("_source_file", "_ingested_date")
        .dropDuplicates(["order_id"])
    )


@dlt.table(
    name="orders_quarantine",
    comment="Silver quarantine: orders that failed quality expectations. Used for investigation and reprocessing.",
    table_properties={"quality": "quarantine"},
    partition_cols=["_ingested_date"],
)
@dlt.expect_or_drop("is_quarantined",
    "order_id IS NULL OR customer_id IS NULL OR amount <= 0")
def orders_quarantine() -> DataFrame:
    """Capture records that fail Silver quality checks."""
    return (
        dlt.read_stream("orders_raw")
        .withColumn("_quarantine_reason", lit("Failed Silver expectations"))
        .withColumn("_quarantine_at", current_timestamp())
    )


# ══════════════════════════════════════════════════════════════════════════════
# GOLD LAYER — Analytics-ready aggregations
# ══════════════════════════════════════════════════════════════════════════════

@dlt.table(
    name="daily_revenue",
    comment=(
        "Gold: daily revenue aggregation. "
        "Contains total_revenue, order_count, unique_customers, avg_order_value per day. "
        "Use for trend analysis, period-over-period comparison, and KPI dashboards. "
        "Only includes confirmed, shipped, and delivered orders. "
        "Updated by orders pipeline, version: "  + PIPELINE_VERSION
    ),
    table_properties={
        "quality": "gold",
        "pipelines.autoOptimize.zOrderCols": "date",
    },
    partition_cols=["date"],
)
@dlt.expect("valid_revenue", "total_revenue > 0")
@dlt.expect("valid_date", "date IS NOT NULL")
def daily_revenue() -> DataFrame:
    """Daily revenue KPI aggregation from Silver orders."""
    return (
        dlt.read("orders")
        .filter(col("status").isin("confirmed", "shipped", "delivered"))
        .withColumn("date", col("order_date"))
        .groupBy("date")
        .agg(
            spark_sum("amount").alias("total_revenue"),
            count("order_id").alias("order_count"),
            countDistinct("customer_id").alias("unique_customers"),
            avg("amount").alias("avg_order_value"),
        )
        .withColumn("_updated_at", current_timestamp())
        .withColumn("_pipeline_version", lit(PIPELINE_VERSION))
    )


@dlt.table(
    name="customer_lifetime_value",
    comment=(
        "Gold: customer lifetime value (CLV) aggregation. "
        "Contains total_orders, total_spent, avg_order_value, first_order_date, last_order_date per customer. "
        "Use for customer segmentation, churn analysis, and marketing targeting. "
        "Only includes orders with final statuses (shipped, delivered)."
    ),
    table_properties={"quality": "gold"},
)
@dlt.expect("valid_customer", "customer_id IS NOT NULL")
def customer_lifetime_value() -> DataFrame:
    """Customer lifetime value aggregation from Silver orders."""
    return (
        dlt.read("orders")
        .filter(col("status").isin("shipped", "delivered"))
        .groupBy("customer_id")
        .agg(
            count("order_id").alias("total_orders"),
            spark_sum("amount").alias("total_spent"),
            avg("amount").alias("avg_order_value"),
            col("order_date").cast("date").alias("first_order_date"),
            col("order_date").cast("date").alias("last_order_date"),
        )
        .withColumn("_updated_at", current_timestamp())
        .withColumn("_pipeline_version", lit(PIPELINE_VERSION))
    )
