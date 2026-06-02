# Spec: Orders Bronze Ingestion

**Change ID**: 20260602-orders-bronze-ingestion  
**Version**: 1.0.0  
**Status**: approved  
**Spec type**: Data Pipeline Feature  

---

## 1. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Auto Loader reads JSON files from `s3://raw-sales/orders/` using `cloudFiles` format | MUST |
| FR-02 | All raw fields are preserved in Bronze (no transformation) | MUST |
| FR-03 | Audit columns `_source`, `_ingested_at`, `_file_path`, `_pipeline_version` are added | MUST |
| FR-04 | Records with null `order_id` are routed to quarantine | MUST |
| FR-05 | Records with `amount` outside [0, 999999.99] are routed to quarantine | MUST |
| FR-06 | Quality score is logged to MLflow on every run | MUST |
| FR-07 | Pipeline runs daily, triggered by `orders_pipeline_job` task `ingest_bronze` | MUST |
| FR-08 | Checkpoint is stored at `dbfs:/dbde/checkpoints/orders_raw/` | MUST |
| FR-09 | `trigger(availableNow=True)` is used (batch, not continuous) | MUST |
| FR-10 | Schema hints are provided to prevent schema inference cost | SHOULD |

---

## 2. Data contract

### Output table: `<catalog>.bronze_sales.orders_raw`

| Column | Type | Source | Description |
|---|---|---|---|
| `order_id` | STRING | `$.order_id` | Raw order ID |
| `customer_id` | STRING | `$.customer_id` | Raw customer ID |
| `order_date` | STRING | `$.order_date` | Raw date string (unconformed) |
| `status` | STRING | `$.status` | Raw status string |
| `amount` | DOUBLE | `$.amount` | Raw amount |
| `currency` | STRING | `$.currency` | Raw currency |
| `customer_email` | STRING | `$.customer_email` | Raw email (PII — masked in Silver) |
| `shipping_address` | STRING | `$.shipping_address` | Raw address (PII — masked in Silver) |
| `_source` | STRING | Framework | Source identifier: `orders_raw` |
| `_ingested_at` | TIMESTAMP | Framework | Auto Loader ingest timestamp |
| `_file_path` | STRING | Auto Loader | Source file path |
| `_pipeline_version` | STRING | Widget | Pipeline version |

**Partition key**: `_ingested_date` (derived from `_ingested_at`)  
**Storage mode**: Append-only  
**Location**: `s3://delta-lake/<env>/bronze_sales/orders_raw/`

---

## 3. Quality checks

| Check name | Column | Rule | Action |
|---|---|---|---|
| `order_id_not_null` | `order_id` | IS NOT NULL | QUARANTINE |
| `amount_range` | `amount` | BETWEEN 0 AND 999999.99 | QUARANTINE |

**Target quality score**: ≥ 0.95 (Bronze standard)

---

## 4. Acceptance criteria

- [ ] AC-01: Table `bronze_sales.orders_raw` exists in dev/stg/prod with correct schema
- [ ] AC-02: All AC columns from data contract are present
- [ ] AC-03: Records with null `order_id` do NOT appear in `orders_raw`; they appear in quarantine
- [ ] AC-04: MLflow experiment `/dbde-framework/bronze_sales` contains a run after each pipeline execution with `quality_score` metric
- [ ] AC-05: `ruff check` passes with zero errors
- [ ] AC-06: `pytest framework/tests/test_ingest.py` passes (≥ 3 unit tests)
- [ ] AC-07: `databricks bundle validate --target dev` passes

---

## 5. Non-functional requirements

- **Idempotency**: Re-running the pipeline on the same source files must not create duplicate Bronze records (Auto Loader checkpoint guarantees this)
- **Performance**: Must process 10M records/day within 30 minutes on a 2-worker cluster
- **Observability**: MLflow run must include `records_processed`, `records_quarantined`, `quality_score`
- **Security**: No credentials in code; use `dbutils.secrets.get("dbde-secrets", "s3-key")` pattern

---

## 6. Dependencies

- `framework/src/config.py` — `FrameworkConfig.from_widget()`
- `framework/src/pipeline.py` — `PipelineOrchestrator.ingest_bronze()`
- `framework/src/quality.py` — `DataQualityRunner.run()`
- `framework/src/logging.py` — `pipeline_run()` context manager
- Unity Catalog schemas from `databricks/sql/create_schemas.sql` (must be pre-created)
