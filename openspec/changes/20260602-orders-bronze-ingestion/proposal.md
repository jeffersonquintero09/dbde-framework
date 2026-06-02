# Proposal: Bronze Ingestion for Orders Domain

**ID**: 20260602-orders-bronze-ingestion  
**Date**: 2026-06-02  
**Status**: approved  
**Effort**: M  
**Author**: DBDE Framework Team  
**Reviewer**: Data Engineering Chapter  

---

## Problem

The Sales domain needs to ingest raw order events from cloud storage (S3 prefix `s3://raw-sales/orders/`) into the Bronze layer of the DBDE Framework. Currently there is no automated, governed ingestion pipeline for this data. Manual exports are used, causing:

- No audit trail for raw records
- No schema enforcement on ingest
- No quarantine routing for malformed records
- 4-hour data delay for downstream Silver and Gold consumers

## Proposed solution

Build a **Bronze ingestion pipeline** for the orders domain using:
- Auto Loader (`cloudFiles`) reading JSON files from `s3://raw-sales/orders/`
- `trigger(availableNow=True)` for daily batch execution
- Append-only write to `<catalog>.bronze_sales.orders_raw`
- Basic quality checks (not-null order_id, amount range) with QUARANTINE routing
- MLflow run tracking for observability
- Databricks Job task (`ingest_bronze`) wired into `orders_pipeline_job.yml`

## Affected layers

- [x] Bronze — primary target
- [ ] Silver — unaffected (existing pipeline consumes Bronze)
- [ ] Gold — unaffected
- [ ] MCP — unaffected
- [ ] Genie — unaffected

## Out of scope

- Schema evolution handling (deferred to ADR-001 follow-up)
- Real-time streaming mode (batch is sufficient for current SLA)
- Backfill of historical files (separate task, post-MVP)

## Acceptance criteria

1. `bronze_sales.orders_raw` is populated daily by 05:00 UTC
2. Quality score ≥ 0.95 logged to MLflow
3. Malformed records route to `quarantine_sales.orders_raw_quarantine`
4. CI passes: `pytest`, `ruff`, `databricks bundle validate`
5. Data contract `docs/data_contracts/orders-bronze.md` created
