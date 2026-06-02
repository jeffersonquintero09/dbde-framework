# SKILL: Databricks Patterns — Platform-Specific Best Practices
# Applies to: All agents working with Databricks infrastructure
# Covers: DLT, Unity Catalog, Asset Bundles, Databricks Apps, Genie Space

## Purpose
Databricks-specific implementation patterns and configuration guidance.

---

## 1. Delta Live Tables (DLT) Architecture

```python
import dlt
from pyspark.sql.functions import col, current_timestamp, lit

# Three-layer DLT: Bronze → Silver → Gold in one pipeline file

# Bronze: streaming ingestion
@dlt.table(
    comment="Bronze: raw events from Auto Loader",
    table_properties={"quality": "bronze", "delta.enableChangeDataFeed": "true"},
    partition_cols=["_ingested_date"],
)
@dlt.expect_or_drop("has_id", "entity_id IS NOT NULL")
def entity_raw():
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaLocation", "/dbde/schema/entity_raw")
        .load(spark.conf.get("pipeline.source_path"))
        .withColumn("_ingested_at", current_timestamp())
        .withColumn("_ingested_date", col("_ingested_at").cast("date"))
    )

# Silver: cleaned stream
@dlt.table(comment="Silver: cleaned entity data")
@dlt.expect_or_drop("valid_id", "entity_id IS NOT NULL AND length(entity_id) > 0")
@dlt.expect_or_warn("valid_amount", "amount >= 0")
def entity():
    return dlt.read_stream("entity_raw") \
        .withColumn("_processed_at", current_timestamp())

# Gold: batch aggregation (reads from Silver with dlt.read — not streaming)
@dlt.table(comment="Gold: daily KPIs")
def entity_daily_kpi():
    from pyspark.sql.functions import sum, count, date_trunc
    return (
        dlt.read("entity")
        .withColumn("date", date_trunc("day", col("event_date")).cast("date"))
        .groupBy("date")
        .agg(sum("amount").alias("total"), count("entity_id").alias("count"))
    )
```

---

## 2. Databricks Asset Bundles — Target promotion

```yaml
# databricks.yml structure
bundle:
  name: my-feature

targets:
  dev:
    mode: development      # enables dev-mode isolation (user prefix)
    workspace:
      host: ${var.DATABRICKS_HOST_DEV}
    variables:
      catalog: main_dev
      is_development: true

  stg:
    workspace:
      host: ${var.DATABRICKS_HOST_STG}
    variables:
      catalog: main_stg
      is_development: false

  prod:
    workspace:
      host: ${var.DATABRICKS_HOST_PROD}
    variables:
      catalog: main_prod
```

**Deploy commands:**
```bash
databricks bundle validate                    # Validate config
databricks bundle deploy --target dev         # Deploy to dev
databricks bundle run --target dev orders_pipeline_job  # Run job
databricks bundle destroy --target dev        # Tear down dev resources
```

---

## 3. Unity Catalog — Three-Level Namespace

```python
# Always use 3-level names: catalog.schema.table
table_full = "main_prod.silver_sales.orders"

# Read
df = spark.read.table("main_prod.silver_sales.orders")

# Write (Delta format implied for UC tables)
df.write.mode("overwrite").saveAsTable("main_prod.gold_sales.daily_revenue")

# SQL
spark.sql("SELECT * FROM main_prod.gold_sales.daily_revenue LIMIT 10")

# NEVER use 2-level names in production code
# BAD: spark.read.table("silver_sales.orders")
```

---

## 4. Databricks Secrets (no hardcoded credentials)

```python
# In notebooks (dbutils)
token = dbutils.secrets.get(scope="dbde-prod", key="api-token")
conn_str = dbutils.secrets.get(scope="dbde-prod", key="jdbc-connection-string")

# In Python modules (env vars set by Databricks secrets injection)
import os
token = os.environ["API_TOKEN"]  # Injected via cluster env vars from secret scope

# In Databricks SDK (automatic auth via env vars or profile)
from databricks.sdk import WorkspaceClient
client = WorkspaceClient()  # Uses DATABRICKS_HOST + DATABRICKS_TOKEN from env

# NEVER do:
token = "dapiXXXXXXXX"  # Hardcoded credential — fails security scan
```

---

## 5. MLflow Integration

```python
import mlflow
from mlflow.tracking import MlflowClient

# Set experiment (use workspace path, not numeric ID)
mlflow.set_experiment("/dbde-framework/silver_sales")

with mlflow.start_run(run_name="silver_transform_orders") as run:
    mlflow.log_param("catalog", "main_prod")
    mlflow.log_param("merge_keys", "order_id")
    mlflow.log_metric("rows_processed", 100_000)
    mlflow.log_metric("quality_score", 0.9987)
    mlflow.set_tag("layer", "silver")
    mlflow.set_tag("env", "prod")

    # Log model or artifact
    mlflow.spark.log_model(
        spark_model=model,
        artifact_path="model",
        registered_model_name="orders-classifier",
    )
```

---

## 6. Genie Space Table Preparation

Gold tables consumed by Genie Space must have rich comments:

```sql
-- Set table-level comment (context for Genie)
COMMENT ON TABLE main_prod.gold_sales.daily_revenue IS
'Daily revenue aggregation. Contains total_revenue, order_count, unique_customers per calendar day.
Use for: daily revenue trends, period-over-period comparison, KPI dashboards.
Grain: one row per calendar date. Only confirmed, shipped, delivered orders included.
Updated: daily at 04:00 UTC. Owner: data-engineering@company.com.';

-- Set column-level comments (Genie uses these for natural language queries)
ALTER TABLE main_prod.gold_sales.daily_revenue
  ALTER COLUMN total_revenue COMMENT 'Sum of order amounts in USD for the day. Includes confirmed, shipped, delivered orders only.';

ALTER TABLE main_prod.gold_sales.daily_revenue
  ALTER COLUMN unique_customers COMMENT 'Count of distinct customer_ids who placed orders that day.';
```

---

## 7. Databricks Apps (Gradio/Streamlit)

```python
# app.py — Databricks Apps entrypoint
import gradio as gr
from databricks.sdk import WorkspaceClient

def query_data(table_name: str) -> str:
    client = WorkspaceClient()  # Auto-auth in Databricks Apps runtime
    result = client.statement_execution.execute_statement(
        warehouse_id=os.environ["DATABRICKS_SQL_WAREHOUSE_ID"],
        statement=f"SELECT COUNT(*) FROM {table_name}",
        wait_timeout="30s",
    )
    rows = result.result.data_array
    return str(rows[0][0]) if rows else "No data"

demo = gr.Interface(fn=query_data, inputs="text", outputs="text")

if __name__ == "__main__":
    demo.launch(server_port=int(os.environ.get("PORT", 8080)))
```

---

## 8. Model Serving (Feature Store + MLflow)

```python
# Register model to Unity Catalog model registry
mlflow.set_registry_uri("databricks-uc")

with mlflow.start_run():
    mlflow.sklearn.log_model(
        sk_model=model,
        artifact_path="model",
        registered_model_name="main_prod.ml_sales.order_classifier",
        # Feature Store lookup (optional)
        input_example=X_test[:5],
    )

# Transition to production alias
client = MlflowClient()
client.set_registered_model_alias(
    name="main_prod.ml_sales.order_classifier",
    alias="production",
    version="3",
)
```

---

## 9. Change Data Feed (CDF)

```python
# Enable CDF on table
spark.sql("ALTER TABLE main_prod.silver_sales.orders SET TBLPROPERTIES ('delta.enableChangeDataFeed' = true)")

# Read CDF changes since last processed version
df_changes = (
    spark.read
    .format("delta")
    .option("readChangeFeed", "true")
    .option("startingVersion", last_processed_version)  # Store in metadata table
    .table("main_prod.silver_sales.orders")
)

# Filter by change type
inserts = df_changes.filter("_change_type = 'insert'")
updates = df_changes.filter("_change_type = 'update_postimage'")
deletes = df_changes.filter("_change_type = 'delete'")
```
