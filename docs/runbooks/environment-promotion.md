# Environment Promotion — DBDE Framework

> **Audiencia**: Data Engineers, DevOps, Arquitectos  
> **Propósito**: Formalizar la promoción de cambios entre ambientes (dev → staging → production)

---

## 1. Ambientes

| Ambiente | Catalog | Propósito | Branch | Schedule |
|---|---|---|---|---|
| **dev** | `main_dev` | Desarrollo activo, iteración rápida | `feature/*` | Manual (triggered) |
| **staging** | `main_stg` | Validación pre-producción, smoke tests | `main` | Scheduled 06:00 UTC |
| **production** | `main_prod` | Producción, SLAs estrictos | tags `v*` | Scheduled 04:00 UTC |

---

## 2. Pipeline de Promoción

```mermaid
flowchart LR
    DEV[dev\nfeature/*] -->|PR + CI ✅| MAIN[main\nmerge]
    MAIN -->|bundle validate ✅| STG[staging\ndeploy auto]
    STG -->|smoke tests ✅\n24h monitoring| PROD[production\nmanual approval]
    PROD -->|tag v*| DONE[✅ Released]
    
    style DEV fill:#666,color:#fff
    style STG fill:#c8a000,color:#000
    style PROD fill:#4a9,color:#fff
    style DONE fill:#49a,color:#fff
```

---

## 3. Gates por Ambiente

### Dev → Staging

| Gate | Requisito | Automatizado |
|---|---|---|
| G1 | PR aprobado por ≥1 reviewer | No (manual) |
| G2 | `ruff check` pasa (0 errors) | ✅ CI |
| G3 | `pytest framework/tests/` pasa | ✅ CI |
| G4 | `databricks bundle validate --target dev` | ✅ CI |
| G5 | Bandit SAST: 0 high/medium issues | ✅ CI |
| G6 | Spec artifacts completos (proposal + specs + design + tasks + contract) | ✅ CI (openspec-check) |

### Staging → Production

| Gate | Requisito | Automatizado |
|---|---|---|
| G7 | `databricks bundle deploy --target stg` exitoso | ✅ CI/CD |
| G8 | Smoke test: job ejecuta sin errores en stg | ✅ CI/CD |
| G9 | Quality score ≥ 0.99 en tablas Silver stg | Manual (MLflow review) |
| G10 | Row count consistency Bronze → Silver en stg | Manual |
| G11 | Data freshness ≤ SLA (ej. 2h) en stg | Manual |
| G12 | Aprobación manual de Data Lead | No (GitHub Environment) |
| G13 | `databricks bundle deploy --target prod` | Manual trigger |

---

## 4. Asset Bundle Target Configuration

```yaml
# databricks/bundles/databricks.yml
targets:
  dev:
    mode: development
    default: true
    variables:
      catalog: "main_dev"
      cluster_node_type: "i3.xlarge"
      min_workers: 1
      max_workers: 4
    run_as:
      service_principal_name: "dbde-dev-sp"
    
  stg:
    mode: production
    variables:
      catalog: "main_stg"
      cluster_node_type: "i3.2xlarge"
      min_workers: 2
      max_workers: 8
    run_as:
      service_principal_name: "dbde-stg-sp"
    schedule:
      quartz_cron_expression: "0 0 6 * * ?"
      pause_status: UNPAUSED
    
  prod:
    mode: production
    variables:
      catalog: "main_prod"
      cluster_node_type: "i3.4xlarge"
      min_workers: 4
      max_workers: 16
    run_as:
      service_principal_name: "dbde-prod-sp"
    schedule:
      quartz_cron_expression: "0 0 4 * * ?"
      pause_status: UNPAUSED
    permissions:
      - group_name: "data-engineering"
        permission_level: CAN_MANAGE
      - group_name: "data-analysts"
        permission_level: CAN_VIEW
```

---

## 5. Comandos de Promoción

```bash
# Validar bundle en dev
databricks bundle validate --target dev

# Deploy a dev (automático en push a feature/*)
databricks bundle deploy --target dev
databricks bundle run --target dev orders_pipeline_job

# Deploy a staging (automático en merge a main)
databricks bundle deploy --target stg
databricks bundle run --target stg orders_pipeline_job

# Deploy a prod (manual con aprobación en GitHub Environments)
databricks bundle deploy --target prod

# Rollback
databricks bundle deploy --target prod --var pipeline_version=<previous-version>
```

---

## 6. Rollback Strategy

| Escenario | Acción |
|---|---|
| Job falla en stg | Fix en feature branch → nuevo PR → re-deploy stg |
| Job falla en prod (primeras 24h) | Rollback a versión anterior: `--var pipeline_version=<prev>` |
| Datos corruptos en prod | Restaurar desde Delta time travel: `RESTORE TABLE main_prod.silver_sales.orders TO VERSION AS OF <version>` |
| Schema breaking change | Unfreeze contract → nuevo change → re-deploy |

---

## 7. Service Principals requeridos

| SP Name | Scope | Permissions |
|---|---|---|
| `dbde-dev-sp` | dev catalog | CREATE_TABLE, READ, WRITE |
| `dbde-stg-sp` | stg catalog | CREATE_TABLE, READ, WRITE |
| `dbde-prod-sp` | prod catalog | CREATE_TABLE, READ, WRITE, MANAGE |
| `gha-deploy` | All catalogs | Bundle deploy + job run |
