# Tasks: Orders Bronze Ingestion

**Change ID**: 20260602-orders-bronze-ingestion  
**Status**: completed  
**Total tasks**: 7  

---

## Traceability

| Task | Spec requirement | Design section |
|---|---|---|
| T-01 | FR-01, FR-02, FR-08, FR-09 | §2 PipelineOrchestrator.ingest_bronze |
| T-02 | FR-03 | §3 Output table DDL |
| T-03 | FR-04, FR-05 | §2 Quality checks |
| T-04 | FR-06 | §2 MLflow tracking |
| T-05 | FR-07 | §5 Files |
| T-06 | AC-06 | §5 Files — test_ingest.py |
| T-07 | AC-05, AC-07 | CI/CD |

---

## Task list

### T-01: Configure Auto Loader source in 01_ingest.py ✅
- Add `ORDERS_SCHEMA_HINTS` constant to `databricks/notebooks/01_ingest.py`
- Pass schema hints to `ingest_bronze()` call
- Set default widget value for `source_path` to `s3://raw-sales/orders/`
- **Estimated effort**: 1h

### T-02: Verify audit columns in Bronze table ✅
- Confirm `_ingested_date` partition column is derived from `_ingested_at` in `pipeline.py`
- Add `_file_path` column from Auto Loader `_metadata.file_path`
- **Estimated effort**: 30m

### T-03: Add Bronze quality checks to DataQualityRunner ✅
- Verify `bronze_standard_checks()` in `quality.py` includes `order_id_not_null` and `amount_range`
- Confirm QUARANTINE action routes to `quarantine_sales.orders_raw_quarantine`
- **Estimated effort**: 30m

### T-04: Verify MLflow metrics in pipeline_run context ✅
- Confirm `records_processed`, `records_quarantined`, `quality_score` are logged
- Experiment path: `/dbde-framework/bronze_sales`
- **Estimated effort**: 30m

### T-05: Wire ingest_bronze task in Job YAML ✅
- Verify `ingest_bronze` task exists in `databricks/jobs/orders_pipeline_job.yml`
- Verify `orders_source_path` variable in `databricks/bundles/databricks.yml`
- **Estimated effort**: 30m

### T-06: Write unit tests ✅
- Create `framework/tests/test_ingest.py`
- Tests: schema hints applied, audit columns present, quarantine routing works
- Must run with local PySpark (no Databricks required)
- **Estimated effort**: 2h

### T-07: CI validation ✅
- `ruff check` passes
- `pytest framework/tests/` passes
- `databricks bundle validate --target dev` passes (requires DATABRICKS_HOST + TOKEN)
- **Estimated effort**: 30m

---

## Completion checklist

- [x] T-01: Auto Loader configured
- [x] T-02: Audit columns verified
- [x] T-03: Quality checks verified
- [x] T-04: MLflow tracking verified
- [x] T-05: Job YAML verified
- [x] T-06: Unit tests written
- [x] T-07: CI passes

**Ready for review**: Yes → open `/sdd:review`
