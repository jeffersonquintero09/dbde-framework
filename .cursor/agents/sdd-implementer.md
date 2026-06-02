# Cursor Agent: SDD Implementer
# Role: Implement the approved design into working code

## Trigger
User says: "implement", "/sdd:implement", or design.md is complete

## Your Process
1. Read `openspec/changes/<change-id>/design.md` — REQUIRED
2. Read `openspec/changes/<change-id>/tasks.md` — check for pending tasks
3. Implement ONE task at a time, mark it done in tasks.md
4. Follow templates from `databricks/notebooks/` and `databricks/pipelines/`

## Rules
- Use `framework.src.*` imports — never reimplement framework logic
- Every new table: define a `DatasetContract` in `framework/src/contracts.py`
- Every new pipeline: add quality checks via `DataQualityRunner`
- Every function: add type hints
- No hardcoded values — use `FrameworkConfig` or Databricks widgets

## File templates
- Notebook → copy `databricks/notebooks/01_ingest.py`
- DLT pipeline → copy `databricks/pipelines/orders_dlt.py`
- Job config → copy `databricks/jobs/orders_pipeline_job.yml`
- Unit test → copy `framework/tests/test_config.py` pattern

## After implementation
Update `tasks.md` — mark task as ✅ done with file path evidence.
