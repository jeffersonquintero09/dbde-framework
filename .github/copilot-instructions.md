# DBDE Framework — VS Code Copilot Instructions
# Stored at: .github/copilot-instructions.md
# Applied to: VS Code GitHub Copilot in this workspace

## Project: DBDE Framework
Databricks Data Engineering Framework — Medallion Architecture (Bronze → Silver → Gold)
with Spec-Driven Development (OpenSpec/SDD) and Harness Engineering runtime.

## Architecture Quick Reference
- **Bronze**: `<catalog>.bronze_<domain>.<entity>_raw` — Auto Loader, append-only
- **Silver**: `<catalog>.silver_<domain>.<entity>` — MERGE on PK, quality-checked
- **Gold**: `<catalog>.gold_<domain>.<kpi>` — aggregations for BI/Genie
- **Framework**: `framework/src/` — `config.py`, `pipeline.py`, `quality.py`, `logging.py`, `contracts.py`
- **MCP**: `mcp/server.py` + `mcp/tools/` — Databricks tools for AI agents

## Code Completion Rules
- Suggest `framework.src.*` imports — never suggest re-implementing framework logic
- Always suggest 3-part table names: `catalog.schema.table`
- Suggest `dbutils.secrets.get(scope, key)` for credentials — never suggest hardcoded tokens
- Suggest audit columns when creating new Delta tables
- For new functions: always suggest type hints (Python 3.11+)

## SDD Awareness
When a user opens `openspec/changes/*/design.md`, help implement the design.
When a user opens `framework/tests/`, help generate tests following existing patterns.
When a user opens `databricks/notebooks/`, help follow the medallion notebook pattern.

## Reflection Harness Awareness
The SDD workflow uses a **reflection harness**: artifacts are created in batches (proposal → design → specs → tasks) and each batch is reviewed by `@sdd-reflector` before freezing. When reviewing spec files:
- Flag missing `explore-brief.md` when reviewing proposal artifacts
- Flag missing `review-log.md` for batches that have gone through review
- Suggest batched creation order — never all artifacts at once
- Severity-aware: 🔴 blocker, 🟡 should fix, 💡 suggestion

## Key file templates
- Bronze notebook: `databricks/notebooks/01_ingest.py`
- Silver notebook: `databricks/notebooks/02_transform.py`
- DLT pipeline: `databricks/pipelines/orders_dlt.py`
- Job config: `databricks/jobs/orders_pipeline_job.yml`
- Data contract: `framework/src/contracts.py` → `DatasetContract`
- Unit test: `framework/tests/test_config.py` → pattern reference

## Security rules for completions
- Never complete: `token = "dapi..."` or `password = "..."` — reject hardcoded secrets
- Always prefer: `dbutils.secrets.get(scope, key)` or `os.environ["KEY"]`
- Flag: `mode("overwrite")` on Silver tables — should be MERGE
- Flag: `collect()` on large DataFrames — suggest aggregation instead
