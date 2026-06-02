# Runbook: Data Quality Failure

**Audience**: Data Engineering + Data Analysts on-call  
**Trigger**: Quality score < threshold in MLflow, or Genie Space reports anomalous data  
**SLA**: Acknowledge within 30 min, notify stakeholders within 1 hour

---

## 1. Locate the quality failure

Quality metrics are logged to MLflow on every pipeline run:

```
Databricks workspace → Experiments → /dbde-framework/silver_<domain>
→ Latest run → Metrics tab
```

Key metrics:
- `quality_score` — must be ≥ 0.99 (Silver), ≥ 0.95 (Bronze)
- `null_rate_<column>` — per-column null rate
- `records_quarantined` — records routed to quarantine
- `records_processed` — total records in run
- `freshness_hours` — hours since latest record

---

## 2. Severity classification

| Quality Score | Severity | Action |
|---|---|---|
| ≥ 0.99 | OK | No action |
| 0.95 – 0.99 | WARNING | Monitor, investigate trend |
| 0.90 – 0.95 | HIGH | Block Gold publish, alert stakeholders |
| < 0.90 | CRITICAL | Stop pipeline, incident response |

---

## 3. Investigate quarantine records

```sql
-- Overview of quarantine causes
SELECT
  _quarantine_reason,
  COUNT(*) AS record_count,
  MIN(_quarantine_at) AS first_seen,
  MAX(_quarantine_at) AS last_seen
FROM main_prod.quarantine_sales.orders_quarantine
WHERE _quarantine_at >= current_date()
GROUP BY _quarantine_reason
ORDER BY record_count DESC;

-- Sample of failed records
SELECT * FROM main_prod.quarantine_sales.orders_quarantine
WHERE _quarantine_at >= current_date()
  AND _quarantine_reason LIKE '%amount%'
LIMIT 50;
```

---

## 4. Common failure causes and fixes

### Null rate spike on required column

**Cause**: Upstream source changed field name or stopped populating it.

**Fix**:
1. Check source system with data owner
2. If temporary: add WARN-level check (not FAIL) while upstream fixes
3. If permanent schema change: open SDD proposal for contract update

```python
# Temporary: downgrade to WARN in quality.py check
DataQualityCheck(
    name="order_id_not_null",
    column="order_id",
    check_type="not_null",
    action=QualityAction.WARN,  # Changed from FAIL temporarily
)
```

### Referential integrity failure

**Cause**: Orders reference customer IDs that don't exist in customer table.

**Fix**:
1. Check if customer pipeline ran before orders pipeline:
   ```sql
   SELECT COUNT(*) FROM main_prod.silver_crm.customers
   WHERE _processed_at >= current_date();
   ```
2. Reorder job task dependencies if needed (update `databricks/jobs/orders_pipeline_job.yml`)

### Amount range failure

**Cause**: Fraudulent orders or data entry error.

**Fix**:
1. Sample affected records:
   ```sql
   SELECT order_id, amount, created_at, customer_id
   FROM main_prod.quarantine_sales.orders_quarantine
   WHERE _quarantine_reason = 'amount_out_of_range'
   ORDER BY ABS(amount) DESC LIMIT 50;
   ```
2. Escalate to Fraud team if pattern detected
3. Adjust range check threshold if legitimate business change

---

## 5. Reprocess quarantine records (when root cause is fixed)

```python
# In a Databricks notebook:
from framework.src.pipeline import PipelineOrchestrator

orch = PipelineOrchestrator(config)

# Re-read quarantine, fix, and upsert to Silver
quarantine_df = spark.table("main_prod.quarantine_sales.orders_quarantine") \
    .filter("_quarantine_reason = 'amount_out_of_range'") \
    .filter("_quarantine_at >= current_date()")

# Apply fix (e.g., cap amount)
fixed_df = quarantine_df.withColumn("amount", F.least(F.col("amount"), F.lit(999999.99)))

orch.upsert_to_delta(fixed_df, "main_prod.silver_sales.orders", ["order_id"])
```

---

## 6. Stakeholder notification template

```
Subject: [DATA QUALITY] orders pipeline — quality score degraded (YYYY-MM-DD)

Hi team,

The orders data pipeline quality score dropped to X.XX (threshold: 0.99) 
today at HH:MM UTC.

Root cause: <brief description>
Impact: <affected tables / dashboards>
Status: <investigating / resolved>
ETA: <resolution ETA>

Affected Genie dashboards: <list>

We'll update you within 1 hour.
— Data Engineering
```

---

## 7. Post-incident

- [ ] Archive quarantine records with root cause tag
- [ ] Add new quality check if failure mode not covered
- [ ] Update data contract in `docs/data_contracts/` if thresholds changed
- [ ] Open SDD proposal if source schema changed
- [ ] Update this runbook if new investigation steps were needed
