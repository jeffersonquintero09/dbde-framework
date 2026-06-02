# DBDE Framework — Skills para Claude Code / Genie Code

## Skill: Data Engineering Core Patterns

### Pipeline medallion estándar

```python
# Bronze: ingesta raw sin transformaciones
def ingest_bronze(source_path: str, target_table: str, config: FrameworkConfig):
    df = spark.readStream.format("cloudFiles") \
        .option("cloudFiles.format", "json") \
        .option("cloudFiles.schemaLocation", config.checkpoint_path + "/schema") \
        .load(source_path)
    
    df = df.withColumn("_ingested_at", current_timestamp()) \
           .withColumn("_source_file", input_file_name())
    
    df.writeStream \
        .format("delta") \
        .outputMode("append") \
        .option("checkpointLocation", config.checkpoint_path + "/bronze") \
        .toTable(target_table)

# Silver: limpieza, conformación, deduplicación
def transform_silver(source_table: str, target_table: str, key_columns: list[str]):
    df = spark.readStream.format("delta").table(source_table)
    df_clean = df.dropDuplicates(key_columns).filter(col("order_id").isNotNull())
    
    df_clean.writeStream \
        .format("delta") \
        .outputMode("update") \
        .foreachBatch(lambda batch, _: upsert_to_delta(batch, target_table, key_columns)) \
        .option("checkpointLocation", config.checkpoint_path + "/silver") \
        .start()

# Gold: agregaciones para consumo
def publish_gold(source_table: str, target_table: str):
    df = spark.read.table(source_table)
    agg = df.groupBy("product_id", "date").agg(
        sum("amount").alias("total_revenue"),
        count("order_id").alias("order_count")
    )
    agg.write.format("delta").mode("overwrite") \
       .option("overwriteSchema", "true").saveAsTable(target_table)
```

### Auto Loader con schema evolution

```python
df = spark.readStream \
    .format("cloudFiles") \
    .option("cloudFiles.format", "parquet") \
    .option("cloudFiles.schemaEvolutionMode", "addNewColumns") \
    .option("cloudFiles.schemaLocation", schema_path) \
    .option("cloudFiles.inferColumnTypes", "true") \
    .load(source_path)
```

### Idempotent upsert (merge)

```python
from delta.tables import DeltaTable

def upsert_to_delta(df, target_table: str, merge_keys: list[str]):
    condition = " AND ".join([f"target.{k} = source.{k}" for k in merge_keys])
    DeltaTable.forName(spark, target_table) \
        .merge(df.alias("source"), condition) \
        .whenMatchedUpdateAll() \
        .whenNotMatchedInsertAll() \
        .execute()
```

### SCD Type 2 con Delta

```python
def scd2_merge(df_new, target_table: str, key_col: str, tracked_cols: list[str]):
    delta_table = DeltaTable.forName(spark, target_table)
    change_condition = " OR ".join([f"target.{c} != source.{c}" for c in tracked_cols])
    
    delta_table.alias("target").merge(
        df_new.alias("source"),
        f"target.{key_col} = source.{key_col} AND target.is_current = true"
    ).whenMatchedUpdate(
        condition=change_condition,
        set={"is_current": "false", "end_date": "current_timestamp()"}
    ).whenNotMatchedInsert(values={
        **{c: f"source.{c}" for c in df_new.columns},
        "is_current": "true",
        "start_date": "current_timestamp()",
        "end_date": "null"
    }).execute()
```

### Particionado óptimo

```python
# Bronze: particionar por fecha de ingesta
df.write.partitionBy("_ingested_date").format("delta").saveAsTable(table)

# Silver: particionar por fecha del negocio
df.write.partitionBy("order_date").format("delta").saveAsTable(table)

# Gold: sin partición o por métrica principal
df.write.format("delta").saveAsTable(table)
```

### Z-Order para optimización de consultas

```python
spark.sql(f"""
    OPTIMIZE {catalog}.{schema}.{table}
    ZORDER BY (customer_id, order_date)
""")
```

---

## Gestión de errores y cuarentena

```python
from pyspark.sql.functions import col, when

def route_with_quarantine(df, rules: dict, quarantine_table: str):
    """Envía filas inválidas a cuarentena y procesa las válidas."""
    condition = " AND ".join(rules.values())
    
    valid = df.filter(condition)
    invalid = df.filter(f"NOT ({condition})") \
                .withColumn("_error_reason", lit("failed_quality_check")) \
                .withColumn("_quarantined_at", current_timestamp())
    
    invalid.write.format("delta").mode("append").saveAsTable(quarantine_table)
    return valid
```

---

## Naming conventions

| Entidad | Patrón |
|---|---|
| Catalog | `<org>_<env>` ej: `acme_prod` |
| Schema bronze | `bronze_<domain>` |
| Schema silver | `silver_<domain>` |
| Schema gold | `gold_<domain>` |
| Tabla raw | `<source>_raw` |
| Tabla silver | `<entity>` |
| Tabla gold | `<metric>_<grain>` |
| Checkpoint | `/Volumes/<catalog>/checkpoints/<pipeline>` |
| Schema location | `/Volumes/<catalog>/schema/<pipeline>` |

---

## Databricks Secrets (seguridad)

```python
# CORRECTO: usar Databricks Secrets
token = dbutils.secrets.get(scope="myapp", key="api-token")
host = dbutils.secrets.get(scope="myapp", key="source-host")

# INCORRECTO: nunca hardcodear
# token = "dapiXXXXXX"  ← PROHIBIDO
```
