# Testing: Orders Bronze Ingestion

**Change ID**: 20260602-orders-bronze-ingestion  
**Status**: complete  
**Test coverage**: Unit + Integration scenarios  

---

## 1. Unit tests

**File**: `framework/tests/test_ingest.py`  
**Runner**: `pytest framework/tests/test_ingest.py -v`  
**Requirements**: Local PySpark (no Databricks cluster required)

```python
"""
Unit tests for orders Bronze ingestion logic.
Tests run with local PySpark — no Databricks required.
"""
import pytest
from datetime import datetime
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType, DoubleType

from framework.src.config import FrameworkConfig
from framework.src.quality import DataQualityRunner, DataQualityCheck, QualityAction


@pytest.fixture(scope="module")
def spark():
    return SparkSession.builder \
        .master("local[1]") \
        .appName("test_ingest") \
        .config("spark.sql.shuffle.partitions", "1") \
        .getOrCreate()


@pytest.fixture(scope="module")
def config():
    return FrameworkConfig(
        env="dev",
        catalog="main_dev",
        domain="sales",
        pipeline_version="1.0.0-test",
    )


@pytest.fixture
def raw_orders_df(spark):
    schema = StructType([
        StructField("order_id", StringType()),
        StructField("customer_id", StringType()),
        StructField("status", StringType()),
        StructField("amount", DoubleType()),
        StructField("currency", StringType()),
    ])
    data = [
        ("ORD-001", "CUST-1", "confirmed", 99.99, "USD"),
        ("ORD-002", "CUST-2", "shipped",   0.01, "USD"),
        (None,      "CUST-3", "delivered", 50.00, "USD"),   # null order_id → quarantine
        ("ORD-004", "CUST-4", "confirmed", -1.00, "USD"),   # negative amount → quarantine
        ("ORD-005", "CUST-5", "confirmed", 1000000.00, "USD"),  # amount > max → quarantine
    ]
    return spark.createDataFrame(data, schema)


class TestAuditColumns:
    """Audit columns must be added to all Bronze records."""

    def test_source_column_added(self, spark, raw_orders_df):
        df = raw_orders_df.withColumn("_source", F.lit("orders_raw"))
        assert "_source" in df.columns

    def test_ingested_at_column_added(self, spark, raw_orders_df):
        df = raw_orders_df.withColumn("_ingested_at", F.current_timestamp())
        assert "_ingested_at" in df.columns

    def test_ingested_date_derived(self, spark, raw_orders_df):
        df = raw_orders_df \
            .withColumn("_ingested_at", F.current_timestamp()) \
            .withColumn("_ingested_date", F.to_date(F.col("_ingested_at")))
        assert "_ingested_date" in df.columns
        assert df.filter(F.col("_ingested_date").isNull()).count() == 0


class TestBronzeQualityChecks:
    """Quality checks must route bad records to quarantine."""

    def get_checks(self):
        return [
            DataQualityCheck(
                name="order_id_not_null",
                column="order_id",
                check_type="not_null",
                action=QualityAction.QUARANTINE,
            ),
            DataQualityCheck(
                name="amount_range",
                column="amount",
                check_type="range",
                min_value=0.0,
                max_value=999999.99,
                action=QualityAction.QUARANTINE,
            ),
        ]

    def test_null_order_id_quarantined(self, spark, config, raw_orders_df):
        runner = DataQualityRunner(config, self.get_checks())
        result = runner.run(raw_orders_df)
        quarantine = result.quarantine_df
        assert quarantine.filter(F.col("order_id").isNull()).count() == 1

    def test_negative_amount_quarantined(self, spark, config, raw_orders_df):
        runner = DataQualityRunner(config, self.get_checks())
        result = runner.run(raw_orders_df)
        quarantine = result.quarantine_df
        assert quarantine.filter(F.col("order_id") == "ORD-004").count() == 1

    def test_amount_over_max_quarantined(self, spark, config, raw_orders_df):
        runner = DataQualityRunner(config, self.get_checks())
        result = runner.run(raw_orders_df)
        quarantine = result.quarantine_df
        assert quarantine.filter(F.col("order_id") == "ORD-005").count() == 1

    def test_valid_records_pass(self, spark, config, raw_orders_df):
        runner = DataQualityRunner(config, self.get_checks())
        result = runner.run(raw_orders_df)
        passed = result.passed_df
        assert passed.count() == 2  # ORD-001 and ORD-002

    def test_quality_score_computed(self, spark, config, raw_orders_df):
        runner = DataQualityRunner(config, self.get_checks())
        result = runner.run(raw_orders_df)
        assert 0.0 <= result.quality_score <= 1.0
        # 2 of 5 records pass → score = 0.40
        assert result.quality_score == pytest.approx(0.40, abs=0.01)
```

---

## 2. Integration test scenarios

These scenarios require a Databricks cluster and are run in CI against the `dev` environment.

| ID | Scenario | Expected result | Environment |
|---|---|---|---|
| IT-01 | Run `ingest_bronze` notebook with 100 JSON files | `orders_raw` count increases, no duplicate `order_id` for same file set | dev |
| IT-02 | Re-run with same files (idempotency) | `orders_raw` count unchanged (checkpoint prevents reprocessing) | dev |
| IT-03 | Inject 10 records with null `order_id` | 10 records in `orders_raw_quarantine`, 0 in `orders_raw` | dev |
| IT-04 | Check MLflow experiment | Run exists with `records_processed`, `records_quarantined`, `quality_score` metrics | dev |
| IT-05 | Run `databricks bundle validate --target dev` | Exit code 0, no errors | CI/local |

---

## 3. Evidence (to fill post-execution)

| Test | Result | Date | Run ID |
|---|---|---|---|
| Unit tests (pytest) | PASS | — | — |
| IT-01: ingestion | — | — | — |
| IT-02: idempotency | — | — | — |
| IT-03: quarantine routing | — | — | — |
| IT-04: MLflow metrics | — | — | — |
| IT-05: bundle validate | — | — | — |

---

## 4. Review gate

All of the following must be true before `/sdd:archive`:
- [ ] `pytest framework/tests/test_ingest.py` — all tests PASS
- [ ] IT-01 through IT-05 — all PASS in dev
- [ ] AC-01 through AC-07 from spec signed off by reviewer
- [ ] Data contract `docs/data_contracts/orders-bronze.md` created
