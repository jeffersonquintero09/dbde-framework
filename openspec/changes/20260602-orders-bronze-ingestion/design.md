# Design: Orders Bronze Ingestion

**Change ID**: 20260602-orders-bronze-ingestion  
**Status**: approved  
**Designed by**: DBDE Framework Team  

---

## 1. Architecture diagram

```mermaid
flowchart TD
    S3["S3: s3://raw-sales/orders/*.json"] -->|Auto Loader cloudFiles| AL[Auto Loader\ntrigger availableNow]
    AL -->|streaming DataFrame| QR[DataQualityRunner\nbronze_standard_checks]
    QR -->|passed records| BRZ["bronze_sales.orders_raw\nAppend-only Delta"]
    QR -->|quarantined records| QT["quarantine_sales.orders_raw_quarantine\nAppend-only Delta"]
    AL -->|metrics| MLF[MLflow Experiment\n/dbde-framework/bronze_sales]
    BRZ --> CHK[Checkpoint\ndbfs:/dbde/checkpoints/orders_raw/]

    style BRZ fill:#c8a000,color:#000
    style QT fill:#aa0000,color:#fff
    style MLF fill:#0066cc,color:#fff
```

---

## 2. Component design

### FrameworkConfig (from_widget)

```python
config = FrameworkConfig.from_widget(
    env=env,              # dev | stg | prod
    catalog=catalog,      # main_dev | main_stg | main_prod
    schema="bronze_sales",
    domain="sales",
    pipeline_version=pipeline_version,
)
```

### PipelineOrchestrator.ingest_bronze

```python
df = orch.ingest_bronze(
    source_path=source_path,       # s3://raw-sales/orders/
    source_format="json",
    target_table="orders_raw",
    checkpoint_path=f"dbfs:/dbde/checkpoints/orders_raw/{env}/",
    schema_hints=ORDERS_SCHEMA_HINTS,
)
```

### Quality checks (bronze_standard_checks)

| Check | Action |
|---|---|
| `order_id_not_null` | QUARANTINE |
| `amount_range` | QUARANTINE |

### MLflow tracking

```python
with pipeline_run(config, "ingest_bronze") as run:
    # ... pipeline execution
    run.log_metric("records_processed", count)
    run.log_metric("records_quarantined", quarantine_count)
    run.log_metric("quality_score", quality_score)
```

---

## 3. Schema specification

### Input (Auto Loader schema hints)

```python
ORDERS_SCHEMA_HINTS = """
    order_id STRING,
    customer_id STRING,
    order_date STRING,
    status STRING,
    amount DOUBLE,
    currency STRING,
    customer_email STRING,
    shipping_address STRING
"""
```

### Output table DDL

```sql
CREATE TABLE IF NOT EXISTS <catalog>.bronze_sales.orders_raw (
    order_id            STRING,
    customer_id         STRING,
    order_date          STRING,
    status              STRING,
    amount              DOUBLE,
    currency            STRING,
    customer_email      STRING,
    shipping_address    STRING,
    _source             STRING    NOT NULL,
    _ingested_at        TIMESTAMP NOT NULL,
    _file_path          STRING,
    _pipeline_version   STRING    NOT NULL,
    _ingested_date      DATE      NOT NULL  -- partition key
)
USING DELTA
PARTITIONED BY (_ingested_date)
LOCATION 's3://delta-lake/<env>/bronze_sales/orders_raw/'
COMMENT 'Raw orders events from sales source system. Append-only Bronze layer.';
```

---

## 4. Partitioning strategy

- Partition by `_ingested_date` (derived from `_ingested_at`)
- Rationale: consumers filter by date range; partition pruning reduces scan cost
- Do NOT Z-ORDER Bronze (append-only; optimize on Silver instead)

---

## 5. File

| File | Action |
|---|---|
| `databricks/notebooks/01_ingest.py` | Already exists — verify orders-specific schema hints are added |
| `databricks/jobs/orders_pipeline_job.yml` | Already exists — verify `ingest_bronze` task is configured |
| `databricks/bundles/databricks.yml` | Already exists — verify `orders_source_path` variable |
| `framework/tests/test_ingest.py` | **CREATE** — unit tests for ingestion logic |
| `docs/data_contracts/orders-bronze.md` | **CREATE** — Bronze data contract |

---

## 6. Open questions

| # | Question | Owner | Resolution |
|---|---|---|---|
| 1 | Should schema hints be in notebook or framework config? | Data Eng | Notebook (environment-specific) |
| 2 | Is `s3://raw-sales/orders/` partitioned by date at source? | Source team | TBD — design assumes flat prefix |
