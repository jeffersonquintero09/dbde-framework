# ADR-001: Use DLT Streaming Over Custom Spark Streaming

**Status**: Accepted  
**Date**: 2026-06-02  
**Author**: DBDE Framework Team  
**Reviewers**: Data Engineering Chapter

---

## Context

We needed a streaming ingestion and transformation layer for the medallion architecture. The alternatives were:

1. Custom PySpark Structured Streaming notebooks
2. Databricks Delta Live Tables (DLT) with streaming tables
3. Kafka Connect + custom consumers

The primary use case is Auto Loader-based ingestion from cloud storage (S3/ADLS/GCS) into Bronze tables, with downstream Silver transformations.

---

## Decision

We chose **Delta Live Tables (DLT) with streaming tables** as the primary pattern for pipelines that require continuous ingestion or low-latency processing.

For batch pipelines that run daily and have no latency SLA below 1 hour, we use **Auto Loader in triggered batch mode** (Structured Streaming with `trigger(availableNow=True)`) inside Databricks Jobs notebooks.

---

## Rationale

### Why DLT

| Factor | Custom Streaming | DLT |
|---|---|---|
| Checkpoint management | Manual, error-prone | Automatic |
| Schema evolution | Manual handler | Built-in `schemaEvolution` |
| Data quality | Custom implementation | `@dlt.expect_*` decorators |
| Observability | Requires custom metrics | Built-in event log |
| Retries & recovery | Manual | Automatic |
| Backfill | Manual reprocessing | `FULL REFRESH` command |
| Maintenance overhead | High | Low |

### Why NOT custom streaming

- Custom Structured Streaming requires managing checkpoints, schema drift, failure recovery, and observability instrumentation — all non-differentiated work.
- DLT provides `@dlt.expect_or_drop`, `@dlt.expect_or_fail` natively, eliminating our custom `DataQualityRunner` on the hot path.
- DLT pipelines integrate with Unity Catalog lineage out of the box.

### Batch vs. DLT decision rule

```
latency SLA < 1 hour?
  YES → DLT streaming pipeline
  NO  → Auto Loader + trigger(availableNow=True) in Databricks Job
```

---

## Consequences

**Positive**:
- Reduced operational overhead for streaming pipelines
- Native data lineage in Unity Catalog
- Quality expectations are code-reviewable and version-controlled
- `FULL REFRESH` enables safe backfills without checkpoint management

**Negative**:
- DLT pipelines cannot be unit-tested with local PySpark (requires Databricks cluster)
- DLT pricing model (DBU multiplier) is higher than standard notebooks for the same compute
- Less flexibility for advanced streaming patterns (e.g., custom state management)

**Mitigations**:
- Unit tests cover `framework/src/` logic; DLT table definitions are integration-tested via Asset Bundle CI
- Cost is offset by reduced operational toil and incident frequency
- Complex stateful patterns fall back to custom Structured Streaming with DLT Bronze as source

---

## References

- [DLT documentation](https://docs.databricks.com/delta-live-tables/index.html)
- `databricks/pipelines/orders_dlt.py` — reference implementation
- [ADR-003](ADR-003-asset-bundles.md) — deployment mechanism for DLT pipelines
