# KIRO IDE — Steering: DBDE Framework
# Kiro reads .kiro/steering/ files as always-active context
# Reference: https://kiro.dev/docs/steering

## Project: DBDE Framework
Databricks Data Engineering Framework with Spec-Driven Development.

## Architecture
- **Bronze**: Raw ingestion via Auto Loader → append-only Delta tables
- **Silver**: Cleaned, merged, quality-checked → idempotent MERGE
- **Gold**: Aggregated KPIs → analytics-ready, Genie Space ready
- **Framework runtime**: `framework/src/` — config, pipeline, quality, logging, contracts
- **MCP server**: `mcp/server.py` — Databricks tools for agents

## Non-negotiable rules
1. Read `AGENTS.md` before implementing anything
2. No implementation without `openspec/changes/<id>/design.md`
3. Three-level table names: `catalog.schema.table` — always
4. No hardcoded credentials
5. All new tables: add audit columns (`_ingested_at`/`_processed_at`, `_pipeline_version`)

## File templates
| What | Template |
|------|----------|
| New Bronze notebook | `databricks/notebooks/01_ingest.py` |
| New Silver notebook | `databricks/notebooks/02_transform.py` |
| New DLT pipeline | `databricks/pipelines/orders_dlt.py` |
| New job config | `databricks/jobs/orders_pipeline_job.yml` |
| New data contract | `framework/src/contracts.py` → `DatasetContract` |
| Unit test | `framework/tests/test_config.py` |

## SDD workflow (Reflection Harness)

```
Explore → explore-brief → Propose → ⬤ Reflect → ❄️ Freeze → Design → ⬤ Reflect → ❄️ Freeze → Specs → ⬤ Reflect → ❄️ Freeze → Tasks → ⬤ Reflect → Implement → Verify → Archive
```

### Batched Creation (CRITICAL)
1. `proposal.md` → `@sdd-reflector` (DIFFERENT LLM) → fix 🔴 → ❄️ FREEZE
2. `design.md` → `@sdd-reflector` (vs frozen proposal) → fix 🔴 → ❄️ FREEZE
3. `specs/*.md` → `@sdd-reflector` (vs frozen) → fix 🔴 → ❄️ FREEZE
4. `tasks.md` → `@sdd-reflector` (vs all frozen) → fix 🔴 → DONE

**Rules**: MAX_ROUNDS=5 · Frozen=immutable · Reflector=read-only · After explore: create `explore-brief.md` · After each reflect: append to `review-log.md`

All artifacts in `openspec/changes/YYYYMMDD-<name>/`
