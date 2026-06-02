# Observability — DBDE Framework

> **Propósito**: Formalizar la observabilidad como parte integral del framework, no como agregado posterior.  
> **Stack**: MLflow + Unity Catalog Lineage + Databricks SQL Alerts + PagerDuty

---

## 1. Principios

1. **Observability-by-default**: Cada pipeline run debe loguear métricas, no esperar a que alguien las configure
2. **Trazabilidad completa**: Del source file a la Gold table, cada registro tiene lineage en Unity Catalog
3. **Alertas proactivas**: Quality score degradado, pipeline fallido, y frescura SLA roto generan alertas
4. **Métricas estandarizadas**: `records_processed`, `records_quarantined`, `quality_score`, `duration_seconds`, `freshness_hours`

---

## 2. Stack de Observabilidad

```
┌──────────────────────────────────────────────────────────┐
│                  OBSERVABILITY STACK                      │
├───────────────┬──────────────────┬───────────────────────┤
│   MLflow      │  Unity Catalog   │  Databricks SQL       │
│   Experiments │  Lineage         │  Alerts + Dashboards  │
│   + Metrics   │  + Column Tags   │  + Quality Monitors   │
├───────────────┴──────────────────┴───────────────────────┤
│              PagerDuty / Slack / Email                    │
│              (Incident Routing)                           │
└──────────────────────────────────────────────────────────┘
```

---

## 3. Métricas estándar por pipeline

### Bronze (ingestion)

| Métrica | Tipo | Descripción |
|---|---|---|
| `records_processed` | Counter | Total de registros ingeridos |
| `records_quarantined` | Counter | Registros enviados a quarantine |
| `quality_score` | Gauge | Score agregado (0.0–1.0) |
| `ingestion_lag_seconds` | Gauge | Diferencia entre timestamp del source y `_ingested_at` |
| `files_processed` | Counter | Número de archivos procesados |
| `bytes_processed` | Counter | Volumen total de datos ingeridos |

### Silver (transformation)

| Métrica | Tipo | Descripción |
|---|---|---|
| `records_merged` | Counter | Registros insertados o actualizados |
| `records_quarantined` | Counter | Registros que fallaron quality checks |
| `quality_score` | Gauge | Score agregado (must be ≥ 0.99) |
| `null_rate_<column>` | Gauge | Tasa de nulos por columna crítica |
| `duration_seconds` | Gauge | Tiempo total de la transformación |

### Gold (aggregation)

| Métrica | Tipo | Descripción |
|---|---|---|
| `gold_records` | Counter | Total de registros en la Gold table |
| `gold_size_bytes` | Gauge | Tamaño de la Gold table |
| `freshness_hours` | Gauge | Horas desde el último registro en Silver |
| `duration_seconds` | Gauge | Tiempo total de la agregación |

---

## 4. Implementación en código

```python
from framework.src.logging import pipeline_run
from framework.src.config import FrameworkConfig

config = FrameworkConfig.from_widget()

with pipeline_run(config, "transform_silver") as run:
    # --- Pipeline logic ---
    silver_df = transform(df)
    orch.upsert_to_delta(silver_df, target_table, merge_keys)
    
    # --- Standard metrics (automatic via pipeline_run) ---
    run.log_metric("records_processed", silver_df.count())
    run.log_metric("quality_score", quality_result.quality_score)
    run.log_metric("records_quarantined", len(quality_result.quarantine_df))
    run.log_metric("duration_seconds", run.duration)
    
    # --- Custom metrics ---
    run.log_metric("null_rate_customer_id", null_rate)
    run.log_param("merge_keys", ",".join(merge_keys))
```

---

## 5. Unity Catalog Lineage

Lineage es **automático** con UC + Auto Loader + DLT:

```
S3: s3://raw-sales/orders/*.json
  ↓ Auto Loader (automatically captured)
main_prod.bronze_sales.orders_raw
  ↓ MERGE INTO (automatically captured)
main_prod.silver_sales.orders
  ↓ CREATE OR REPLACE TABLE AS (automatically captured)
main_prod.gold_sales.daily_revenue

Consumers: Genie Space, AI/BI Dashboards, Model Serving
```

**Verificación**:
```sql
-- Ver lineage en UI: Catalog Explorer → Table → Lineage tab
-- O vía SQL:
DESCRIBE TABLE EXTENDED main_prod.silver_sales.orders;
SELECT * FROM information_schema.table_lineage 
WHERE source_table = 'main_prod.bronze_sales.orders_raw';
```

---

## 6. Quality Monitors (Unity Catalog)

```python
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()

# Crear monitor de calidad en tabla Silver
w.quality_monitors.create(
    table_name="main_prod.silver_sales.orders",
    output_schema_name="main_prod.monitoring",
    assets_dir="/Workspace/Shared/dbde/monitors/",
    inference_profile="databricks"
)

# Monitoreo continuo de:
# - null rates
# - schema drift
# - freshness
# - data distribution
```

---

## 7. Alertas SQL

```sql
-- Alerta: Quality score degradado
CREATE ALERT main_prod.monitoring.quality_score_alert
USING CRON '0 * * * *'  -- cada hora
AS
  SELECT quality_score, timestamp
  FROM main_prod.mlflow_experiments.silver_metrics
  WHERE quality_score < 0.99
  AND timestamp > current_timestamp() - INTERVAL 1 HOUR;

-- Alerta: Pipeline no ejecutado
CREATE ALERT main_prod.monitoring.pipeline_freshness_alert
USING CRON '0 6 * * *'  -- 06:00 UTC
AS
  SELECT MAX(_processed_at) as last_run
  FROM main_prod.silver_sales.orders
  HAVING last_run < current_date();
```

---

## 8. Dashboards de Observabilidad

| Dashboard | Métricas | Audiencia |
|---|---|---|
| **Pipeline Health** | Runs/day, success rate, avg duration, records/day | Data Engineering |
| **Data Quality** | Quality score trend, null rates, quarantine volume | Data Engineering + Analysts |
| **Data Freshness** | Lag vs SLA, Silver freshness, Gold freshness | BI + Consumers |
| **Cost & Performance** | DBU consumption, cluster utilization, bytes processed | Data Leads + FinOps |

---

## 9. Checklist: ¿Está mi pipeline observable?

Antes de promocionar a producción, verificar:

- [ ] `pipeline_run()` context manager envuelve toda la ejecución
- [ ] Métricas estándar logueadas: `records_processed`, `quality_score`, `records_quarantined`, `duration_seconds`
- [ ] Lineage de Unity Catalog visible en Catalog Explorer
- [ ] Quality monitor configurado en tablas Silver
- [ ] Alerta SQL para quality score < threshold
- [ ] Runbook de pipeline failure actualizado con este pipeline
- [ ] Dashboard de Pipeline Health incluye este pipeline
