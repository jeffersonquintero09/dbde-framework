# SKILL: Data Quality — Validation Patterns and Standards
# Applies to: All agents implementing quality checks or writing expectations
# Language: Python + PySpark + DLT expectations

## Purpose
Standards and patterns for data quality checks across all medallion layers.

---

## 1. Quality Check Taxonomy

| Action      | Description                          | When to use                              |
|-------------|--------------------------------------|------------------------------------------|
| `FAIL`      | Raises exception, halts pipeline     | Zero-tolerance: PK nulls, critical refs  |
| `QUARANTINE`| Routes bad records to quarantine table | Invalid business values, type mismatches |
| `WARN`      | Logs warning, continues             | Non-critical fields, enrichment data     |
| `DROP`      | Silently removes bad records         | Obvious noise: empty strings, test data  |

---

## 2. Standard Check Patterns

### Bronze standard checks
```python
from framework.src.quality import QualityCheck, QualityAction

def bronze_standard_checks(key_column: str) -> list[QualityCheck]:
    return [
        QualityCheck(
            name="not_null_primary_key",
            expression=f"{key_column} IS NOT NULL",
            action=QualityAction.QUARANTINE,
            description=f"Primary key {key_column} must not be null",
        ),
        QualityCheck(
            name="not_empty_primary_key",
            expression=f"length(trim({key_column})) > 0",
            action=QualityAction.QUARANTINE,
        ),
        QualityCheck(
            name="valid_ingested_at",
            expression="_ingested_at IS NOT NULL",
            action=QualityAction.WARN,
        ),
    ]
```

### Silver standard checks
```python
def silver_standard_checks(key_column: str, amount_column: str = None,
                            date_column: str = None) -> list[QualityCheck]:
    checks = [
        QualityCheck("not_null_pk", f"{key_column} IS NOT NULL",
                     action=QualityAction.FAIL),
        QualityCheck("not_null_processed_at", "_processed_at IS NOT NULL",
                     action=QualityAction.WARN),
    ]
    if amount_column:
        checks.append(QualityCheck(
            "non_negative_amount", f"{amount_column} >= 0",
            action=QualityAction.QUARANTINE,
        ))
    if date_column:
        checks.append(QualityCheck(
            "valid_date", f"{date_column} IS NOT NULL AND {date_column} <= current_date()",
            action=QualityAction.WARN,
        ))
    return checks
```

---

## 3. DLT Expectations (declarative quality)

```python
import dlt

# Drop rows that fail — silently filter
@dlt.expect_or_drop("valid_order_id", "order_id IS NOT NULL AND length(trim(order_id)) > 0")

# Warn but keep rows
@dlt.expect_or_warn("valid_status", "status IN ('pending','confirmed','shipped','delivered','cancelled')")

# Fail entire pipeline update
@dlt.expect("has_data", "order_id IS NOT NULL")

# Multiple expectations on one table
@dlt.table(...)
@dlt.expect_all_or_drop({
    "valid_pk": "order_id IS NOT NULL",
    "valid_amount": "amount > 0",
    "valid_customer": "customer_id IS NOT NULL",
})
def orders():
    ...
```

---

## 4. Quality Thresholds

Define thresholds per check when rows are expected to fail occasionally:

```python
QualityCheck(
    name="phone_not_null",
    expression="phone IS NOT NULL",
    action=QualityAction.WARN,
    threshold=0.05,  # WARN only if > 5% of rows fail; below that is acceptable
)
```

**Standard thresholds:**
| Check type         | Recommended threshold | Action     |
|--------------------|-----------------------|------------|
| Primary key null   | 0.0 (zero tolerance)  | FAIL       |
| Business key null  | 0.001 (< 0.1%)        | QUARANTINE |
| Optional field null| 0.20 (< 20%)          | WARN       |
| Domain values      | 0.01 (< 1%)           | QUARANTINE |

---

## 5. Quality Score Formula

$$
quality\_score = 1 - \frac{failed\_rows}{total\_rows}
$$

**SLA targets:**
- Bronze: ≥ 0.90 (90% — raw data, some noise expected)
- Silver: ≥ 0.99 (99% — clean, conformed)
- Gold: ≥ 1.00 (100% — aggregations from valid Silver)

---

## 6. Quarantine Pattern

```python
# Route invalid records to quarantine table instead of dropping
from pyspark.sql.functions import lit, current_timestamp

def quarantine_invalid(df_invalid, quarantine_table: str, reason: str):
    (
        df_invalid
        .withColumn("_quarantine_reason", lit(reason))
        .withColumn("_quarantine_at", current_timestamp())
        .write.format("delta")
        .mode("append")
        .option("mergeSchema", "true")
        .saveAsTable(quarantine_table)
    )
```

**Rules:**
- Quarantine tables: `quarantine_<domain>.<entity>_quarantine`
- Always include `_quarantine_reason` and `_quarantine_at`
- Quarantine records must be reprocessable (do not delete source columns)
- Review quarantine weekly; reprocess after root cause fix

---

## 7. Data Freshness Check

```python
from datetime import datetime, timezone

def check_freshness(spark, table: str, max_age_hours: float = 2.0) -> bool:
    """Check that the table has been updated within SLA."""
    from pyspark.sql.functions import max as spark_max

    latest = spark.read.table(table) \
        .select(spark_max("_processed_at").alias("latest")) \
        .collect()[0]["latest"]

    if latest is None:
        return False

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    age = (now - latest).total_seconds() / 3600
    return age <= max_age_hours
```

**SLA targets by layer:**
| Layer  | Max age  |
|--------|----------|
| Bronze | 4 hours  |
| Silver | 6 hours  |
| Gold   | 8 hours  |

---

## 8. Row Count Consistency

After each layer transition, verify:

$$
bronze\_rows \approx silver\_rows + quarantine\_rows
$$

Tolerance: ≤ 0.1% deviation (accounts for streaming micro-batches in flight).

```python
def assert_row_count_consistency(bronze: int, silver: int, quarantine: int,
                                  tolerance: float = 0.001):
    expected = silver + quarantine
    delta = abs(bronze - expected) / max(bronze, 1)
    assert delta <= tolerance, (
        f"Row count inconsistency: bronze={bronze}, silver={silver}, "
        f"quarantine={quarantine}, delta={delta:.4f}"
    )
```
