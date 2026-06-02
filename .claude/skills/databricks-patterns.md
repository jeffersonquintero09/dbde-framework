# DBDE Framework — Skill: Databricks Patterns

## Delta Live Tables (DLT)

### Pipeline completo Bronze → Silver → Gold

```python
import dlt
from pyspark.sql.functions import *
from pyspark.sql.types import *

# ─── Bronze ───────────────────────────────────────────────────────────────────

@dlt.table(
    name="orders_raw",
    comment="Bronze: raw orders ingested from cloud storage",
    table_properties={
        "quality": "bronze",
        "pipelines.autoOptimize.managed": "true",
        "delta.enableChangeDataFeed": "true"
    }
)
def orders_raw():
    return (
        spark.readStream
            .format("cloudFiles")
            .option("cloudFiles.format", "json")
            .option("cloudFiles.schemaLocation", spark.conf.get("schema_location"))
            .load(spark.conf.get("source_path"))
            .withColumn("_ingested_at", current_timestamp())
            .withColumn("_source_file", input_file_name())
    )


# ─── Silver ───────────────────────────────────────────────────────────────────

@dlt.table(
    name="orders",
    comment="Silver: cleaned and conformed orders",
    table_properties={"quality": "silver"}
)
@dlt.expect_all_or_drop({
    "valid_order_id": "order_id IS NOT NULL",
    "valid_customer": "customer_id IS NOT NULL",
    "valid_amount": "amount > 0",
    "valid_status": "status IN ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled')"
})
def orders():
    return (
        dlt.read_stream("orders_raw")
            .select(
                col("order_id").cast(StringType()),
                col("customer_id").cast(StringType()),
                col("amount").cast(DecimalType(18, 2)),
                col("status").cast(StringType()),
                to_timestamp(col("order_date"), "yyyy-MM-dd").alias("order_date"),
                col("_ingested_at")
            )
            .dropDuplicates(["order_id"])
    )


# ─── Gold ─────────────────────────────────────────────────────────────────────

@dlt.table(
    name="daily_revenue",
    comment="Gold: daily revenue aggregation for BI and Genie Space",
    table_properties={"quality": "gold"}
)
def daily_revenue():
    return (
        dlt.read("orders")
            .filter(col("status").isin("confirmed", "shipped", "delivered"))
            .groupBy(date_trunc("day", col("order_date")).alias("date"))
            .agg(
                sum("amount").alias("total_revenue"),
                count("order_id").alias("order_count"),
                countDistinct("customer_id").alias("unique_customers"),
                avg("amount").alias("avg_order_value")
            )
            .withColumn("_updated_at", current_timestamp())
    )
```

### DLT con parámetros de pipeline

```python
# En el pipeline, leer configuración del contexto
catalog = spark.conf.get("catalog", "main")
schema = spark.conf.get("schema", "bronze_sales")
source_path = spark.conf.get("source_path")
```

### Declarar pipeline en YAML (Asset Bundle)

```yaml
# databricks/pipelines/orders_pipeline.yml
pipelines:
  - name: orders-dlt-pipeline
    target: ${var.catalog}.${var.schema}
    configuration:
      catalog: ${var.catalog}
      source_path: /Volumes/${var.catalog}/raw/orders/
      schema_location: /Volumes/${var.catalog}/schema/orders/
    libraries:
      - notebook:
          path: /Workspace/dbde-framework/databricks/pipelines/orders_dlt.py
    continuous: false
    channel: PREVIEW
    edition: ADVANCED
    photon: true
    clusters:
      - label: default
        autoscale:
          min_workers: 1
          max_workers: 4
```

---

## Databricks Jobs (Asset Bundles)

### Job completo con múltiples tasks

```yaml
# databricks/jobs/orders_pipeline_job.yml
resources:
  jobs:
    orders_pipeline_job:
      name: orders-pipeline-${var.env}
      schedule:
        quartz_cron_expression: "0 0 6 * * ?"
        timezone_id: "America/Bogota"
        pause_status: UNPAUSED
      tasks:
        - task_key: ingest_bronze
          notebook_task:
            notebook_path: /Workspace/dbde-framework/databricks/notebooks/01_ingest.py
            base_parameters:
              catalog: ${var.catalog}
              env: ${var.env}
          job_cluster_key: main_cluster
          
        - task_key: transform_silver
          depends_on:
            - task_key: ingest_bronze
          notebook_task:
            notebook_path: /Workspace/dbde-framework/databricks/notebooks/02_transform.py
            base_parameters:
              catalog: ${var.catalog}
              env: ${var.env}
          job_cluster_key: main_cluster
          
        - task_key: validate_quality
          depends_on:
            - task_key: transform_silver
          notebook_task:
            notebook_path: /Workspace/dbde-framework/databricks/notebooks/03_validate.py
          job_cluster_key: main_cluster
          
        - task_key: publish_gold
          depends_on:
            - task_key: validate_quality
          notebook_task:
            notebook_path: /Workspace/dbde-framework/databricks/notebooks/04_publish.py
          job_cluster_key: main_cluster
          
      job_clusters:
        - job_cluster_key: main_cluster
          new_cluster:
            spark_version: 15.4.x-scala2.12
            node_type_id: Standard_DS3_v2
            autoscale:
              min_workers: 2
              max_workers: 8
            spark_conf:
              spark.databricks.delta.preview.enabled: "true"
            custom_tags:
              framework: dbde
              environment: ${var.env}
              
      email_notifications:
        on_failure:
          - "${var.alert_email}"
```

---

## Unity Catalog — Governance

### Crear estructura completa

```sql
-- Crear catalog por ambiente
CREATE CATALOG IF NOT EXISTS main_dev COMMENT 'Development catalog';
CREATE CATALOG IF NOT EXISTS main_prod COMMENT 'Production catalog';

-- Schemas medallion
CREATE SCHEMA IF NOT EXISTS main_dev.bronze_sales COMMENT 'Raw sales data';
CREATE SCHEMA IF NOT EXISTS main_dev.silver_sales COMMENT 'Cleaned sales data';
CREATE SCHEMA IF NOT EXISTS main_dev.gold_sales COMMENT 'Analytics-ready sales data';

-- Grants
GRANT USE CATALOG ON CATALOG main_dev TO `data-engineers`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA main_dev.bronze_sales TO `data-engineers`;
GRANT SELECT ON SCHEMA main_dev.gold_sales TO `analysts`;
```

### Tags y clasificación de datos

```sql
-- Clasificar columnas con PII
ALTER TABLE main_prod.silver_sales.customers
  ALTER COLUMN email SET TAGS ('pii' = 'true', 'classification' = 'confidential');

ALTER TABLE main_prod.silver_sales.customers
  ALTER COLUMN phone SET TAGS ('pii' = 'true', 'classification' = 'restricted');
```

### Lineage y auditoría

```python
# Activar CDF para lineage completo
spark.sql("""
    ALTER TABLE main_prod.silver_sales.orders
    SET TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')
""")

# Leer cambios para auditoría
changes = spark.read.format("delta") \
    .option("readChangeFeed", "true") \
    .option("startingVersion", 0) \
    .table("main_prod.silver_sales.orders")
```

---

## MLflow integration

### Registrar experimento de pipeline

```python
import mlflow
import mlflow.spark

mlflow.set_experiment("/dbde-framework/pipeline-tracking")

with mlflow.start_run(run_name="orders_pipeline_run"):
    mlflow.log_param("catalog", catalog)
    mlflow.log_param("source_path", source_path)
    mlflow.log_param("pipeline_version", "1.0.0")
    
    # Log métricas del pipeline
    mlflow.log_metric("rows_ingested", df_bronze.count())
    mlflow.log_metric("rows_after_quality", df_silver.count())
    mlflow.log_metric("rows_rejected", rows_rejected)
    mlflow.log_metric("quality_score", quality_score)
    
    # Log artefactos
    mlflow.log_artifact("openspec/changes/orders-pipeline/testing.md")
```

---

## Genie Space (natural language analytics)

### Preparar tabla para Genie

```sql
-- La tabla gold debe tener comentarios detallados para que Genie entienda el contexto
COMMENT ON TABLE main_prod.gold_sales.daily_revenue IS 
    'Daily revenue aggregation. Use for trend analysis, comparison, and forecasting.';

ALTER TABLE main_prod.gold_sales.daily_revenue 
    ALTER COLUMN total_revenue COMMENT 'Sum of all confirmed order amounts in USD for the day';

ALTER TABLE main_prod.gold_sales.daily_revenue 
    ALTER COLUMN order_count COMMENT 'Number of unique orders placed and confirmed that day';
```

### Configurar trusted assets en Genie

```python
# Via SDK
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
# Añadir tabla gold como trusted asset para Genie
w.genie.update_space(
    space_id="your-genie-space-id",
    trusted_assets=["main_prod.gold_sales.daily_revenue"]
)
```

---

## Databricks Apps

### App con Foundation Models

```python
# app.py
from databricks.sdk import WorkspaceClient
from flask import Flask, request, jsonify

app = Flask(__name__)
w = WorkspaceClient()

@app.route("/query", methods=["POST"])
def query_data():
    user_question = request.json["question"]
    
    # Usar Foundation Model para generar SQL
    response = w.serving_endpoints.query(
        name="databricks-meta-llama-3-1-70b-instruct",
        dataframe_records=[{"prompt": f"Generate SQL for: {user_question}"}]
    )
    
    return jsonify({"sql": response.predictions[0]})
```
