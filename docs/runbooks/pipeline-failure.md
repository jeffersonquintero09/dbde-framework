# Runbook: Pipeline Failure

**Audience**: Data Engineering on-call  
**Trigger**: PagerDuty alert `orders-pipeline FAILED` or GitHub Actions deploy failure  
**SLA**: Acknowledge within 15 min, resolve within 2 hours

---

## 1. Identify the failing task

```bash
# Get the latest failed run
databricks jobs list-runs --job-name "orders-pipeline-prod" --limit 5

# Get task-level status
databricks jobs get-run --run-id <RUN_ID>
```

Look for `result_state: FAILED` on a specific task key.

---

## 2. Task-specific resolution

### Task: `ingest_bronze` failed

**Symptoms**: Auto Loader checkpoint issue, malformed files, schema mismatch

**Steps**:
1. Check source path for malformed files:
   ```sql
   SELECT * FROM main_prod.quarantine_sales.orders_raw_quarantine
   ORDER BY _quarantine_at DESC LIMIT 100;
   ```
2. Check Auto Loader error log:
   ```bash
   databricks fs ls dbfs:/dbde/checkpoints/orders_raw/_commits/
   ```
3. If schema mismatch: update schema hint in notebook widget `source_format`
4. Rerun from `ingest_bronze` task only:
   ```bash
   databricks jobs run-now --job-id <JOB_ID> \
     --python-named-params env=prod \
     --only-tasks ingest_bronze
   ```

### Task: `transform_silver` failed

**Symptoms**: Quality check FAIL, merge conflict, type cast error

**Steps**:
1. Check quality report in MLflow:
   ```
   Databricks workspace → Experiments → /dbde-framework/silver_sales → latest run
   ```
2. Check Silver quality score metric. If quality_score < 0.99:
   ```sql
   SELECT * FROM main_prod.quarantine_sales.orders_quarantine
   WHERE _quarantine_at >= current_date()
   ORDER BY _quarantine_at DESC LIMIT 100;
   ```
3. If merge failure: check for schema drift
   ```sql
   DESCRIBE TABLE EXTENDED main_prod.silver_sales.orders;
   ```
4. Fix root cause, then rerun from `transform_silver`:
   ```bash
   databricks jobs run-now --job-id <JOB_ID> --only-tasks transform_silver,validate,publish_gold
   ```

### Task: `validate` failed

**Symptoms**: Row count inconsistency, freshness SLA breach

**Steps**:
1. Run consistency check manually:
   ```sql
   SELECT
     (SELECT COUNT(*) FROM main_prod.bronze_sales.orders_raw
      WHERE _ingested_date = current_date()) AS bronze_count,
     (SELECT COUNT(*) FROM main_prod.silver_sales.orders
      WHERE _processed_at >= current_date()) AS silver_count,
     (SELECT COUNT(*) FROM main_prod.quarantine_sales.orders_quarantine
      WHERE _quarantine_at >= current_date()) AS quarantine_count;
   ```
2. If `bronze > silver + quarantine`: investigate missing records in Silver
3. If freshness failed: check Silver latest record:
   ```sql
   SELECT MAX(_processed_at) FROM main_prod.silver_sales.orders;
   ```
4. Rerun validate after fix:
   ```bash
   databricks jobs run-now --job-id <JOB_ID> --only-tasks validate,publish_gold
   ```

### Task: `publish_gold` failed

**Symptoms**: Gold table overwrite failed, Genie Space reports stale data

**Steps**:
1. Check if Silver is healthy first (validate task must have passed)
2. Check Gold table exists:
   ```sql
   SHOW TABLES IN main_prod.gold_sales;
   ```
3. Rerun Gold only:
   ```bash
   databricks jobs run-now --job-id <JOB_ID> --only-tasks publish_gold
   ```

---

## 3. Escalation

If not resolved in 1 hour:
- Escalate to data lead: `data-leads@company.com`
- Link to failing run URL from Databricks Jobs UI
- Paste task error message from `state_message`

---

## 4. Post-incident

After resolution:
- [ ] Update quarantine records with root cause tag
- [ ] Add quality check if new failure mode discovered
- [ ] Open a proposal in `openspec/changes/` if schema change needed
- [ ] Update this runbook if new steps were required
