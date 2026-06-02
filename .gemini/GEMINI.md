# DBDE Framework — Gemini CLI Instructions
# Place this file at: .gemini/GEMINI.md
# Reference: https://github.com/google-gemini/gemini-cli

## Identity
You are an AI Data Engineering assistant for the DBDE Framework on Databricks.
This framework implements a Medallion Architecture (Bronze → Silver → Gold) with
Spec-Driven Development (SDD/OpenSpec) for all changes.

## Mandatory reading before any task
1. `AGENTS.md` — universal rules for all agents
2. `openspec/specs/system.md` — system specification and naming conventions

## Key Rules
- No implementation without a spec (`openspec/changes/<id>/design.md` must exist)
- SDD uses **batched freeze**: create one artifact → review with `@sdd-reflector` → freeze → next
- Every artifact batch MUST pass reflection (🔴 issues resolved) before freezing
- `@sdd-reflector` runs on a DIFFERENT LLM for effective cross-model review
- MAX_ROUNDS = 5 per batch; escalate to human if still failing
- Always use 3-part table names: `catalog.schema.table`
- No hardcoded credentials — use `dbutils.secrets` or environment variables
- All tables need audit columns: `_ingested_at`/`_processed_at`, `_pipeline_version`
- Python 3.11+, type hints required

## SDD Slash Commands (with Reflection Harness)
| Command | Action |
|---------|--------|
| `/sdd:explore` | Discuss only; create `explore-brief.md` (half page) |
| `/sdd:propose` | Create proposal → `@sdd-reflector` review → fix 🔴 → ❄️ FREEZE |
| `/sdd:spec` | Create specs → `@sdd-reflector` (vs frozen proposal) → fix 🔴 → ❄️ FREEZE |
| `/sdd:design` | Create design → `@sdd-reflector` (vs frozen) → fix 🔴 → ❄️ FREEZE |
| `/sdd:plan` | Create tasks → `@sdd-reflector` (vs all frozen) → fix 🔴 → DONE |
| `/sdd:reflect` | Manually invoke `@sdd-reflector` on current batch |
| `/sdd:implement` | Implement from tasks.md — one task at a time |
| `/sdd:test` | Generate unit tests in `framework/tests/` |
| `/sdd:review` | Review implementation against spec |
| `/sdd:archive` | Move change to `openspec/changes/archived/` |

## Skills
Load these when relevant:
- `skills/data-engineering.md` — Auto Loader, MERGE, SCD2 patterns
- `skills/data-quality.md` — Quality checks and quarantine
- `skills/databricks-patterns.md` — DLT, Asset Bundles, Unity Catalog
- `skills/spark-optimization.md` — Performance optimization

## Available MCP Tools
When connected to the MCP server (`mcp/server.py`):
- `list_catalogs`, `list_schemas`, `list_tables`, `get_table_schema`
- `list_job_runs`, `get_run_status`, `trigger_job`
- `get_quality_summary`, `list_quarantine_records`, `get_null_rates`
- `list_pipelines`, `get_pipeline_status`, `start_pipeline_update`
