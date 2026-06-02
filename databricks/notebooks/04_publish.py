# Databricks notebook source
# DBDE Framework — 04_publish.py
# Layer: Gold — Aggregations, analytics-ready datasets
# SPEC: See openspec/changes/<change-id>/specs/<feature>.md

# ─── Widgets ──────────────────────────────────────────────────────────────────
dbutils.widgets.text("env", "dev", "Environment")
dbutils.widgets.text("catalog", "", "Catalog")
dbutils.widgets.text("silver_schema", "silver_sales", "Silver schema")
dbutils.widgets.text("gold_schema", "gold_sales", "Gold schema")
dbutils.widgets.text("source_table", "orders", "Silver source table")
dbutils.widgets.text("target_table", "daily_revenue", "Gold target table")
dbutils.widgets.text("pipeline_version", "1.0.0", "Pipeline version")

# ─── Imports ──────────────────────────────────────────────────────────────────
import sys
sys.path.insert(0, "/Workspace/dbde-framework")

from pyspark.sql import DataFrame
from pyspark.sql.functions import (
    col, current_timestamp, lit,
    sum as spark_sum, count, countDistinct, avg,
    date_trunc, max as spark_max, min as spark_min
)

from framework.src.logging import get_logger, pipeline_run

logger = get_logger("04_publish")

# ─── Configuration ────────────────────────────────────────────────────────────
env = dbutils.widgets.get("env")
catalog = dbutils.widgets.get("catalog") or f"main_{env}"
silver_schema = dbutils.widgets.get("silver_schema")
gold_schema = dbutils.widgets.get("gold_schema")
source_table = dbutils.widgets.get("source_table")
target_table = dbutils.widgets.get("target_table")
pipeline_version = dbutils.widgets.get("pipeline_version")

source_full = f"{catalog}.{silver_schema}.{source_table}"
target_full = f"{catalog}.{gold_schema}.{target_table}"

logger.info("notebook_start", notebook="04_publish",
            source=source_full, target=target_full)


# ─── Aggregation function ─────────────────────────────────────────────────────
# CUSTOMIZE this function for your specific Gold dataset.
# Each Gold table should have a dedicated aggregate function.

def build_daily_revenue(df: DataFrame) -> DataFrame:
    """
    Build daily revenue Gold table from Silver orders.
    SPEC: gold_daily_revenue - daily aggregation of confirmed orders.

    Target consumers: Genie Space, AI/BI Dashboard, data analysts.
    Comments are important for Genie to understand context.
    """
    return (
        df
        .filter(col("status").isin("confirmed", "shipped", "delivered"))
        .withColumn("date", date_trunc("day", col("order_date")).cast("date"))
        .groupBy("date")
        .agg(
            spark_sum("amount").alias("total_revenue"),
            count("order_id").alias("order_count"),
            countDistinct("customer_id").alias("unique_customers"),
            avg("amount").alias("avg_order_value"),
            spark_max("amount").alias("max_order_value"),
            spark_min("amount").alias("min_order_value"),
        )
        .withColumn("_updated_at", current_timestamp())
        .withColumn("_pipeline_version", lit(pipeline_version))
        .orderBy("date")
    )


# ─── MLflow tracking ──────────────────────────────────────────────────────────
with pipeline_run(
    experiment_path=f"/dbde-framework/{gold_schema}",
    run_name=f"gold_publish_{target_table}",
    params={
        "catalog": catalog,
        "silver_schema": silver_schema,
        "gold_schema": gold_schema,
        "source_table": source_table,
        "target_table": target_table,
    },
    tags={"layer": "gold", "notebook": "04_publish", "env": env}
) as run:

    # ─── Read Silver ──────────────────────────────────────────────────────────
    df_silver = spark.read.table(source_full)
    silver_count = df_silver.count()
    logger.info("silver_read", source=source_full, rows=silver_count)

    # ─── Build Gold ───────────────────────────────────────────────────────────
    df_gold = build_daily_revenue(df_silver)

    # ─── Write to Gold (overwrite full refresh) ───────────────────────────────
    # For incremental patterns, use MERGE instead
    df_gold.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(target_full)

    gold_count = spark.read.table(target_full).count()

    # ─── Add Unity Catalog comments for Genie Space ───────────────────────────
    spark.sql(f"""
        COMMENT ON TABLE {target_full} IS
        'Daily revenue aggregation. Contains total revenue, order count, and customer metrics per day.
         Use for trend analysis, period-over-period comparison, and KPI dashboards.
         Updated by: {source_full} | Pipeline version: {pipeline_version}'
    """)

    # ─── Metrics ──────────────────────────────────────────────────────────────
    revenue_stats = df_gold.agg(
        spark_sum("total_revenue").alias("period_revenue"),
        count("date").alias("days_with_data")
    ).collect()[0]

    run.log_metric("silver_rows_read", silver_count)
    run.log_metric("gold_rows_written", gold_count)
    run.log_metric("total_period_revenue", float(revenue_stats["period_revenue"] or 0))
    run.log_metric("days_with_data", int(revenue_stats["days_with_data"] or 0))
    run.set_tag("publish_status", "success")

    logger.info("publish_complete",
                source=source_full, target=target_full,
                silver_rows=silver_count, gold_rows=gold_count,
                period_revenue=float(revenue_stats["period_revenue"] or 0))

# ─── Display results ──────────────────────────────────────────────────────────
print(f"\n{'='*60}")
print(f"Gold publish complete: {target_full}")
print(f"Silver rows read:  {silver_count:>12,}")
print(f"Gold rows written: {gold_count:>12,}")
print(f"Period revenue: ${float(revenue_stats['period_revenue'] or 0):>12,.2f}")
print(f"{'='*60}")

# Preview
display(spark.read.table(target_full).orderBy(col("date").desc()).limit(10))
