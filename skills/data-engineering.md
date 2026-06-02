# SKILL: Data Engineering — Medallion Architecture Patterns
# Applies to: All agents working on ingestion, transformation, or publishing
# Language: Python + PySpark + Delta Lake

## Purpose
Core patterns for building Bronze → Silver → Gold medallion pipelines on Databricks.

---

## 1. Bronze Ingestion (Auto Loader)

```python
# Bronze: append-only, schema-evolved, no transformations
from pyspark.sql.functions import current_timestamp, col, lit

def ingest_bronze(spark, source_path: str, target_table: str, source_format: str = "json"):
    """
    Ingest raw files into Bronze layer via Auto Loader.
    - Append-only (no deduplication)
    - Schema evolution enabled
    - Includes audit columns: _ingested_at, _ingested_date, _source_file, _pipeline_version
    """
    query = (
        spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", source_format)
        .option("cloudFiles.schemaLocation", f"/dbde/schema/{target_table}")
        .option("cloudFiles.inferColumnTypes", "true")
        .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
        .option("cloudFiles.maxFilesPerTrigger", "1000")
        .load(source_path)
        .withColumn("_ingested_at", current_timestamp())
        .withColumn("_ingested_date", col("_ingested_at").cast("date"))
        .withColumn("_source_file", col("_metadata.file_path"))
        .withColumn("_pipeline_version", lit("1.0.0"))
        .writeStream
        .format("delta")
        .outputMode("append")
        .option("checkpointLocation", f"/dbde/checkpoints/{target_table}")
        .option("mergeSchema", "true")
        .trigger(availableNow=True)        # Trigger-once batch
        .toTable(target_table)
    )
    return query
```

**Rules:**
- Never transform in Bronze — raw as-is
- Partition by `_ingested_date` for time-travel and pruning
- Always use `availableNow=True` for batch jobs; `processingTime="5 minutes"` for streaming

---

## 2. Silver Transformation (Idempotent Upsert)

```python
from delta.tables import DeltaTable
from pyspark.sql import DataFrame

def upsert_to_delta(spark, df: DataFrame, target_table: str, merge_keys: list[str]):
    """
    Idempotent MERGE: upsert new/updated records into Silver.
    - Deduplicates on merge_keys
    - Handles both INSERT (new records) and UPDATE (changed records)
    """
    if not spark.catalog.tableExists(target_table):
        df.write.format("delta").mode("overwrite").saveAsTable(target_table)
        return

    delta_table = DeltaTable.forName(spark, target_table)
    merge_condition = " AND ".join(
        [f"target.{k} = source.{k}" for k in merge_keys]
    )

    (
        delta_table.alias("target")
        .merge(df.alias("source"), merge_condition)
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute()
    )
```

**Rules:**
- Always specify `merge_keys` explicitly — never merge on `*`
- Silver tables must have `_processed_at` and `_pipeline_version` audit columns
- After merge, run quality checks before declaring success

---

## 3. SCD Type 2 (Slowly Changing Dimensions)

```python
from pyspark.sql.functions import current_timestamp, lit, col

def scd2_merge(spark, df_new: DataFrame, target_table: str,
               key_col: str, tracked_cols: list[str]):
    """
    SCD Type 2: expire old records and insert new versions.
    Maintains full history of changes.
    """
    from delta.tables import DeltaTable

    now = current_timestamp()
    FAR_FUTURE = "9999-12-31 23:59:59"

    df_new = df_new \
        .withColumn("_valid_from", now) \
        .withColumn("_valid_to", lit(FAR_FUTURE).cast("timestamp")) \
        .withColumn("_is_current", lit(True))

    if not spark.catalog.tableExists(target_table):
        df_new.write.format("delta").mode("overwrite").saveAsTable(target_table)
        return

    delta = DeltaTable.forName(spark, target_table)
    tracked_change = " OR ".join([
        f"source.{c} != target.{c}" for c in tracked_cols
    ])

    # Expire old records
    (
        delta.alias("target")
        .merge(df_new.alias("source"),
               f"target.{key_col} = source.{key_col} AND target._is_current = true")
        .whenMatchedUpdate(
            condition=tracked_change,
            set={"_valid_to": "source._valid_from", "_is_current": "false"}
        )
        .execute()
    )

    # Insert new versions
    (
        df_new
        .write.format("delta")
        .mode("append")
        .option("mergeSchema", "true")
        .saveAsTable(target_table)
    )
```

---

## 4. Gold Aggregation

```python
from pyspark.sql.functions import sum, count, countDistinct, avg, current_timestamp, lit

def build_gold_daily_revenue(spark, silver_table: str, gold_table: str):
    """
    Build daily revenue Gold table.
    Full overwrite — Gold is always recomputable from Silver.
    """
    df = spark.read.table(silver_table)

    agg = (
        df
        .filter(col("status").isin("confirmed", "shipped", "delivered"))
        .withColumn("date", col("order_date").cast("date"))
        .groupBy("date")
        .agg(
            sum("amount").alias("total_revenue"),
            count("order_id").alias("order_count"),
            countDistinct("customer_id").alias("unique_customers"),
            avg("amount").alias("avg_order_value"),
        )
        .withColumn("_updated_at", current_timestamp())
        .withColumn("_pipeline_version", lit("1.0.0"))
    )

    agg.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(gold_table)
```

**Rules:**
- Gold tables: use `mode("overwrite")` — always recomputable
- Add `COMMENT ON TABLE` for Genie Space context
- Never expose PII columns in Gold

---

## 5. Naming Conventions

| Layer     | Pattern                         | Example                            |
|-----------|---------------------------------|------------------------------------|
| Bronze    | `<catalog>.bronze_<domain>.<entity>_raw` | `main_prod.bronze_sales.orders_raw` |
| Silver    | `<catalog>.silver_<domain>.<entity>`     | `main_prod.silver_sales.orders`     |
| Gold      | `<catalog>.gold_<domain>.<kpi>`          | `main_prod.gold_sales.daily_revenue`|
| Quarantine| `<catalog>.quarantine_<domain>.<entity>_quarantine` | `main_prod.quarantine_sales.orders_quarantine` |
| Checkpoint| `/dbde/checkpoints/<entity>_raw`          | `/dbde/checkpoints/orders_raw`      |
| Schema    | `/dbde/schema/<entity>_raw`               | `/dbde/schema/orders_raw`           |

---

## 6. Audit Columns

Every table must include these columns. Never skip them.

**Bronze:**
```
_ingested_at       TIMESTAMP  — when Auto Loader picked up the file
_ingested_date     DATE       — partition key
_source_file       STRING     — source file path (_metadata.file_path)
_pipeline_version  STRING     — version tag for lineage
```

**Silver:**
```
_processed_at      TIMESTAMP  — when Silver merge ran
_pipeline_version  STRING     — version tag
```

**Gold:**
```
_updated_at        TIMESTAMP  — when Gold aggregation ran
_pipeline_version  STRING
```

---

## 7. Partitioning Strategy

```python
# Bronze: partition by ingestion date (prune by time window)
.partitionBy("_ingested_date")

# Silver: partition by business date if high cardinality; otherwise skip
.partitionBy("order_date")

# Gold: partition by date (usually daily)
.partitionBy("date")
```

**Rules:**
- Partition column cardinality: aim for 10–10,000 distinct values
- Never partition by high-cardinality columns (order_id, UUID)
- After writing, run `OPTIMIZE <table> ZORDER BY (<key>)` on large tables
