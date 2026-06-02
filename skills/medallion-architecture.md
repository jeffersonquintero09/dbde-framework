# SKILL: Medallion Architecture — Design and Decision Guide
# Applies to: Architects and agents designing new data pipelines
# Reference: DBDE Framework system.md

## Purpose
Design guidelines for new Medallion layers. Use when creating a new domain or feature.

---

## 1. Layer Responsibilities

```
Raw Source → [Bronze] → [Silver] → [Gold] → Consumers
                ↓           ↓          ↓
            quarantine  quarantine  always valid
```

| Layer     | Responsibility                   | Transformation level | Idempotent? | Consumers           |
|-----------|----------------------------------|----------------------|-------------|---------------------|
| Bronze    | Raw ingestion, full history      | None (audit only)    | Append-only | Silver pipelines    |
| Silver    | Clean, conform, deduplicate      | Medium               | Yes (MERGE) | Gold, analysts      |
| Gold      | Aggregate, denormalize for BI    | High                 | Yes (overwrite) | Genie, dashboards, apps |
| Quarantine| Store quality failures           | None                 | Append-only | Ops/engineering     |

---

## 2. When to Create a New Table

### Create a new Bronze table when:
- New data source / file format added
- New entity (e.g. `invoices`, `clicks`, `sessions`)
- New ingestion channel (webhook, database CDC, file drop)

### Create a new Silver table when:
- Need a clean, merged version of a Bronze table
- SLA requires deduplication or PK enforcement
- Downstream consumers (Gold, ML) need conformed types

### Create a new Gold table when:
- BI dashboard / Genie Space needs an aggregation
- KPI definition is stable and reusable (e.g. daily_revenue, CLV)
- Consumers can't tolerate Silver-level query complexity

### Do NOT create a new table when:
- The result can be expressed as a view over existing Silver/Gold
- The aggregation is ad-hoc and not reused by 2+ consumers
- The entity is a subset of an existing table (use filter, not new table)

---

## 3. Naming Decision Tree

```
New entity ingestion?
  → Bronze: <catalog>.bronze_<domain>.<entity>_raw
  → Silver: <catalog>.silver_<domain>.<entity>
  
New KPI aggregation?
  → Gold: <catalog>.gold_<domain>.<kpi_name>
  
Daily grain? → daily_<kpi>
Weekly grain? → weekly_<kpi>
By entity? → <entity>_<kpi> (e.g. customer_lifetime_value)

Rejected records?
  → Quarantine: <catalog>.quarantine_<domain>.<entity>_quarantine
```

---

## 4. Domain Catalog

| Domain     | Description                        | Bronze schema       | Silver schema       | Gold schema         |
|------------|------------------------------------|---------------------|---------------------|---------------------|
| sales      | Orders, transactions, revenue      | bronze_sales        | silver_sales        | gold_sales          |
| marketing  | Campaigns, leads, attribution      | bronze_marketing    | silver_marketing    | gold_marketing      |
| product    | Catalog, inventory, pricing        | bronze_product      | silver_product      | gold_product        |
| customers  | Profiles, segments, CLV            | bronze_customers    | silver_customers    | gold_customers      |
| ops        | Pipelines, jobs, SLAs              | bronze_ops          | silver_ops          | gold_ops            |

---

## 5. Data Flow Design Checklist

Before implementing a new feature, confirm:

- [ ] Source system and format identified (JSON/Parquet/CSV/CDC/API)
- [ ] Primary key defined for Silver merge
- [ ] SCD type decided (Type 1 = overwrite, Type 2 = history)
- [ ] Partition column chosen (usually `_ingested_date` for Bronze, business date for Silver)
- [ ] Gold aggregation grain defined (daily/weekly/monthly/by-entity)
- [ ] Genie Space consumers identified (need rich column comments)
- [ ] PII columns tagged in Unity Catalog
- [ ] Quality thresholds agreed with data owner
- [ ] SLA documented in openspec/specs/system.md domain registry
- [ ] Data contract written (framework.src.contracts.DatasetContract)

---

## 6. DLT vs. Notebook Jobs Decision

| Criterion                | Use DLT                      | Use Notebook Jobs              |
|--------------------------|------------------------------|--------------------------------|
| Streaming source         | ✓ Preferred                  | ✓ Also works                   |
| Complex orchestration    | ✗ Limited DAG control        | ✓ Multi-task job               |
| Cost sensitivity         | ✗ Higher (managed cluster)   | ✓ Job cluster = cheaper        |
| Auto-retry on failure    | ✓ Built-in                   | ✓ Configurable per task        |
| Schema evolution         | ✓ Excellent (Auto Loader)    | ✓ With cloudFiles.mergeSchema  |
| DQ expectations          | ✓ Built-in decorators        | ✓ framework.src.quality        |
| Team familiarity         | Medium                        | High                           |

**Recommendation:** Use DLT for streaming Bronze→Silver. Use Notebook Jobs for batch Gold or ad-hoc backfill.

---

## 7. File Size and Compaction

Target file sizes for Delta tables:

| Table size (uncompressed) | Target partition rows | Target file size |
|---------------------------|----------------------|------------------|
| < 1 GB                    | No partitioning      | 128 MB           |
| 1–100 GB                  | Partition by date    | 128–256 MB       |
| > 100 GB                  | Partition + Z-ORDER  | 256–512 MB       |

Schedule `OPTIMIZE` and `VACUUM` via Databricks Lakehouse Monitoring:
```sql
OPTIMIZE main_prod.silver_sales.orders ZORDER BY (order_id);
VACUUM main_prod.silver_sales.orders RETAIN 168 HOURS;  -- 7 days retention
```
