# ADR-003: Databricks Asset Bundles for Deployment

**Status**: Accepted  
**Date**: 2026-06-02  
**Author**: DBDE Framework Team

---

## Context

We needed a deployment mechanism for Databricks resources (jobs, DLT pipelines, clusters) across dev/stg/prod environments. The alternatives were:

1. Databricks Terraform provider (`databricks/terraform-provider-databricks`)
2. Databricks Asset Bundles (DABs) — `databricks.yml`
3. Custom deployment scripts (Python + REST API)
4. Legacy `dbx` CLI

---

## Decision

We use **Databricks Asset Bundles (DABs)** as the single deployment mechanism, defined in `databricks/bundles/databricks.yml`.

Asset Bundles define all Databricks resources (jobs, DLT pipelines, model serving endpoints) as YAML, with target-specific variable overrides for dev/stg/prod.

---

## Rationale

| Factor | Terraform | Asset Bundles | Custom Scripts |
|---|---|---|---|
| Databricks-native | Partial | Yes | Yes |
| Local development | Complex | `databricks bundle run` | Manual |
| CI/CD integration | Mature | Native CLI | Custom |
| Variable substitution | HCL | YAML variables | Manual |
| Drift detection | Yes | Limited | None |
| DLT pipeline support | Partial | Full | Partial |
| Learning curve | High | Low | Low |
| `dbx` migration | N/A | Supported | N/A |

Asset Bundles were chosen because:
- They are the Databricks-recommended replacement for `dbx` and legacy JSON-based job configs
- `databricks bundle validate` can run in CI without a live cluster
- `databricks bundle deploy` + `databricks bundle run` provide a complete deployment + smoke test workflow
- YAML with `${var.*}` substitution is simpler than HCL for data engineers without Terraform expertise

---

## Bundle structure

```
databricks/bundles/
  databricks.yml          # Top-level bundle definition
  resources/
    jobs/                 # Job YAMLs (imported by databricks.yml)
    pipelines/            # DLT pipeline configs
  targets:
    dev:    mode=development, triggered (manual)
    stg:    scheduled (06:00 UTC)
    prod:   scheduled (04:00 UTC), larger cluster, email alerts
```

---

## Consequences

**Positive**:
- All Databricks resources are code-reviewed (no ClickOps)
- `databricks bundle validate` catches errors before cluster time is spent
- Target promotion (dev → stg → prod) is a one-line CLI command
- Variables prevent environment-specific config drift

**Negative**:
- Asset Bundles do not support all Databricks resources (e.g., SQL warehouses must be created separately)
- Drift detection is weaker than Terraform — deleted resources are not automatically destroyed
- `databricks.yml` format evolves quickly; pin Databricks CLI version in CI

**Mitigations**:
- SQL warehouse setup is in `databricks/sql/create_schemas.sql` (run once)
- CI pins Databricks CLI via install script hash
- Terraform is available as an escape hatch for long-lived infrastructure (warehouses, external locations)

---

## References

- [Asset Bundles documentation](https://docs.databricks.com/dev-tools/bundles/index.html)
- `databricks/bundles/databricks.yml` — reference bundle
- `.github/workflows/deploy.yml` — CI/CD integration
