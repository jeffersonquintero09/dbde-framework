# Data Contract: orders — Silver Layer

**Contract version**: 1.0.0  
**Status**: Active  
**Owner**: Data Engineering — Sales Domain  
**Consumers**: BI Team, Genie Space (sales-genie), Fraud Analytics  
**Last updated**: 2026-06-02  
**Review cycle**: Quarterly or on schema change  

---

## Table reference

```
main_prod.silver_sales.orders
```

| Property | Value |
|---|---|
| Layer | Silver |
| Format | Delta |
| Catalog | `main_prod` / `main_stg` / `main_dev` |
| Schema | `silver_sales` |
| Table | `orders` |
| Partition keys | `order_date` |
| Primary key | `order_id` |
| SCD Type | Type 1 (overwrite on MERGE) |
| Retention | 7 years (regulatory) |

---

## Schema

| Column | Type | Nullable | PII | Description |
|---|---|---|---|---|
| `order_id` | STRING | NOT NULL | No | Unique order identifier (source PK) |
| `customer_id` | STRING | NOT NULL | No | Customer identifier (FK to silver_crm.customers) |
| `order_date` | DATE | NOT NULL | No | Order creation date |
| `status` | STRING | NOT NULL | No | Order status: `confirmed`, `shipped`, `delivered`, `cancelled` |
| `amount` | DECIMAL(18,2) | NOT NULL | No | Order total amount (USD) |
| `currency` | STRING | NOT NULL | No | Currency code (ISO 4217), default `USD` |
| `customer_email` | STRING | YES | **YES** | Customer email — masked for non-owners |
| `shipping_address` | STRING | YES | **YES** | Full shipping address — masked for non-owners |
| `_source` | STRING | NOT NULL | No | Source system identifier |
| `_ingested_at` | TIMESTAMP | NOT NULL | No | Auto Loader ingestion timestamp |
| `_processed_at` | TIMESTAMP | NOT NULL | No | Silver MERGE timestamp |
| `_pipeline_version` | STRING | NOT NULL | No | Framework version at processing time |
| `_quality_score` | DOUBLE | NOT NULL | No | Quality score for this record (0.0–1.0) |

---

## Quality rules

| Check | Column | Rule | Action | Threshold |
|---|---|---|---|---|
| `order_id_not_null` | `order_id` | IS NOT NULL | FAIL | 100% |
| `customer_id_not_null` | `customer_id` | IS NOT NULL | QUARANTINE | 99% |
| `amount_positive` | `amount` | > 0 AND ≤ 999999.99 | QUARANTINE | 99% |
| `status_valid` | `status` | IN ('confirmed','shipped','delivered','cancelled') | QUARANTINE | 99.5% |
| `order_date_range` | `order_date` | BETWEEN 2015-01-01 AND today+1d | WARN | 99% |
| `currency_valid` | `currency` | LENGTH = 3 | WARN | 100% |

**Target quality score**: ≥ 0.99  
**Quarantine table**: `main_prod.quarantine_sales.orders_quarantine`

---

## PII classification

| Column | PII Category | Masking Policy |
|---|---|---|
| `customer_email` | Email | Masked to `***@domain.com` for non-owner groups |
| `shipping_address` | Address | Masked to `[REDACTED]` for non-owner groups |

UC column masking function: `main_prod.security.mask_email()` and `mask_address()`  
Owner group: `data-owners-sales`  
See `databricks/sql/create_schemas.sql` for GRANT statements.

---

## SLA

| Metric | Target |
|---|---|
| Daily freshness | Available by 06:00 UTC |
| Quality score | ≥ 0.99 |
| Row count vs. Bronze | ≥ 98% (max 2% quarantined) |
| P99 query latency (1M rows) | ≤ 10s (Z-ORDER on `order_date, customer_id`) |

---

## Lineage

```
S3/ADLS: s3://raw-sales/orders/*.json
  ↓ Auto Loader (01_ingest.py / orders_dlt.py)
main_prod.bronze_sales.orders_raw
  ↓ transform_orders() (02_transform.py / orders_dlt.py)
main_prod.silver_sales.orders          ← this contract
  ↓ build_daily_revenue() (04_publish.py)
main_prod.gold_sales.daily_revenue
```

---

## Breaking change policy

- **Non-breaking** (no consumer notification required): adding nullable columns, loosening quality thresholds, adding new status values
- **Breaking** (requires 30-day notice + consumer approval): dropping columns, renaming columns, changing primary key, tightening quality thresholds
- All breaking changes require a new SDD proposal in `openspec/changes/`

---

## Contacts

| Role | Contact |
|---|---|
| Data owner | `data-engineering@company.com` |
| Schema review | `#data-architecture` Slack |
| PII questions | `privacy@company.com` |
| Consumer onboarding | Open a ticket in JIRA `DE` project |
