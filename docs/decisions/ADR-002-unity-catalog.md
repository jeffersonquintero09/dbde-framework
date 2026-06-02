# ADR-002: Unity Catalog as Governance Layer

**Status**: Accepted  
**Date**: 2026-06-02  
**Author**: DBDE Framework Team

---

## Context

We needed a data governance, security, and discovery layer for the DBDE Framework. The alternatives were:

1. Hive Metastore (legacy, per-workspace)
2. Databricks Unity Catalog (cross-workspace, account-level)
3. External catalog (Apache Atlas / AWS Glue)

---

## Decision

We use **Databricks Unity Catalog** as the single governance layer across all environments (dev, stg, prod) with a 3-level namespace: `catalog.schema.table`.

Catalog naming convention:
- `main_dev` / `main_stg` / `main_prod` — primary catalogs per environment
- Schema naming: `<layer>_<domain>` (e.g., `bronze_sales`, `silver_crm`, `gold_finance`)

---

## Rationale

| Capability | Hive Metastore | Unity Catalog |
|---|---|---|
| Scope | Per workspace | Account-wide |
| Access control | Workspace-level | Column-level, row-level |
| Lineage | None | End-to-end (Auto Loader → Gold) |
| PII classification | Manual | Tags + column masking |
| AI/BI Genie | Not supported | Native integration |
| Audit log | Limited | Full Admin Console audit |
| Cross-workspace sharing | Unsupported | Delta Sharing |

Unity Catalog is the only option that supports:
- Column-level masking for PII (`orders.customer_email`)
- Row-level security by team/region
- End-to-end lineage visualization in Databricks workspace UI
- Genie Space (requires UC tables)

---

## Consequences

**Positive**:
- Single source of truth for table discovery across all teams
- PII handling is automated via column tags — no manual audit
- Data lineage is captured automatically (Auto Loader → Bronze → Silver → Gold)
- AI/BI Genie can query Gold tables with natural language

**Negative**:
- UC requires account-level Databricks configuration (not just workspace)
- Migrating legacy Hive Metastore tables requires manual effort
- Some legacy Spark patterns (e.g., `spark.sql("MSCK REPAIR TABLE")`) don't work in UC

**Mitigations**:
- `databricks/sql/create_schemas.sql` provides all schema/grant setup
- `FrameworkConfig` always resolves full 3-part table names, preventing bare table references
- Legacy tables are accessed via external tables with Unity Catalog external locations

---

## References

- [Unity Catalog documentation](https://docs.databricks.com/data-governance/unity-catalog/index.html)
- `databricks/sql/create_schemas.sql` — schema and grant setup
- `framework/src/config.py` — `FrameworkConfig.table_name()` method
