# Data Contract Template — SDD Artifact

> **Artefacto SDD**: `openspec/changes/<change-id>/contract.md`  
> **Cuándo crearlo**: Después de `specs/*.md`, antes de `tasks.md`  
> **Revisor**: `@sdd-reflector` (contra spec frozen + design frozen)

---

## Propósito

El contrato de datos es un artefacto independiente que declara —con precisión de esquema— qué datos se producen, con qué calidad y bajo qué SLA. Separa el "qué" (specs) del "cómo" (design) y del "con qué estructura" (contract).

---

## Plantilla

```markdown
# Data Contract: <entity-name> — <layer> Layer

**Change**: <change-id>
**Contract version**: 1.0.0
**Status**: draft | approved | active | deprecated
**Owner**: <team>
**Consumers**: <downstream teams/systems>

---

## 1. Table Reference

| Property | Value |
|---|---|
| Layer | bronze | silver | gold |
| Catalog | `<catalog>` |
| Schema | `<layer>_<domain>` |
| Table | `<entity>` |
| Format | Delta |
| Storage mode | append (Bronze) | merge (Silver) | overwrite (Gold) |
| Partition keys | `<columns>` |
| Primary key | `<columns>` |
| SCD Type | 1 | 2 | none |

---

## 2. Schema

| Column | Type | Nullable | PII | Classification | Description |
|---|---|---|---|---|---|
| `<col>` | `<type>` | YES/NO | YES/NO | internal/confidential/restricted | `<desc>` |

### Audit columns (required on all tables)

| Column | Type | Layer | Description |
|---|---|---|---|
| `_source` | STRING | Bronze | Source system identifier |
| `_ingested_at` | TIMESTAMP | Bronze | Auto Loader ingestion timestamp |
| `_file_path` | STRING | Bronze | Source file path |
| `_ingested_date` | DATE | Bronze | Partition date |
| `_processed_at` | TIMESTAMP | Silver/Gold | Transformation timestamp |
| `_pipeline_version` | STRING | Silver/Gold | Framework version at processing |
| `_quality_score` | DOUBLE | Silver | Quality score for record (0.0–1.0) |

---

## 3. Quality Rules

| Check ID | Column | Rule | Action | Threshold |
|---|---|---|---|---|
| `<name>_not_null` | `<col>` | NOT NULL | FAIL / QUARANTINE / WARN / DROP | 100% |
| `<name>_range` | `<col>` | BETWEEN <min> AND <max> | QUARANTINE | 99% |
| `<name>_valid` | `<col>` | IN (<values>) | WARN | 99.5% |

**Target quality score**: ≥ 0.99 (Silver) | ≥ 0.95 (Bronze)

---

## 4. PII Classification

| Column | PII Category | Masking Policy | Owner Group |
|---|---|---|---|
| `<col>` | Email / Address / SSN / Phone | `<masking function>` | `<group>` |

---

## 5. SLA

| Metric | Target |
|---|---|
| Freshness | Available by HH:MM UTC |
| Quality score | ≥ X.XX |
| Row count vs upstream | ≥ XX% |
| P99 query latency | ≤ Xs |

---

## 6. Lineage

```
Source System / Cloud Storage
  ↓ (Auto Loader / DLT)
<catalog>.<bronze_schema>.<entity>_raw
  ↓ (transform_<entity>)
<catalog>.<silver_schema>.<entity>        ← this contract
  ↓ (build_<kpi>)
<catalog>.<gold_schema>.<kpi>
```

---

## 7. Breaking Change Policy

- **Non-breaking**: adding nullable columns, loosening thresholds, adding status values
- **Breaking** (30-day notice): dropping columns, renaming, changing PK, tightening thresholds
```

---

## Reglas del contrato

1. **Todo cambio que cree o modifique una tabla DEBE tener un `contract.md`**
2. El contrato se crea después de `specs/*.md` y antes de `tasks.md`
3. El contrato es revisado por `@sdd-reflector` contra spec + design frozen
4. Una vez aprobado, el contrato se congela — los cambios al esquema requieren nuevo change
5. Los contratos activos se versionan en `docs/data_contracts/<entity>-<layer>.md`

---

## Ejemplo mínimo

```markdown
# Data Contract: orders — Silver Layer

## Table Reference
| Catalog | main_prod | Schema | silver_sales | Table | orders |
| Storage | merge | PK | order_id | Partition | order_date |

## Schema
| Column | Type | Nullable | PII |
|---|---|---|---|
| order_id | STRING | NO | No |
| customer_id | STRING | NO | No |
| amount | DECIMAL(18,2) | NO | No |
| customer_email | STRING | YES | YES |

## Quality
| order_id_not_null | order_id | NOT NULL | FAIL | 100% |
| amount_range | amount | > 0 AND ≤ 999999.99 | QUARANTINE | 99% |

## SLA
| Freshness | 06:00 UTC | Quality | ≥ 0.99 | P99 latency | ≤ 10s |
```
