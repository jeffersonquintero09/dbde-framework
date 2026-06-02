"""
DBDE Framework — Unit Tests: Data Quality Module
"""
import pytest
from unittest.mock import MagicMock, patch

from framework.src.quality import (
    DataQualityRunner,
    QualityCheck,
    QualityAction,
    bronze_standard_checks,
    silver_standard_checks,
)


class TestQualityCheck:

    def test_quality_check_creation(self):
        check = QualityCheck(
            name="not_null_id",
            expression="id IS NOT NULL",
            action=QualityAction.FAIL,
        )
        assert check.name == "not_null_id"
        assert check.action == QualityAction.FAIL
        assert check.threshold == 0.0

    def test_bronze_standard_checks(self):
        checks = bronze_standard_checks("order_id")
        assert len(checks) >= 1
        assert any(c.name == "not_null_order_id" for c in checks)
        assert all(c.action == QualityAction.QUARANTINE for c in checks)

    def test_silver_standard_checks(self):
        checks = silver_standard_checks("order_id", amount_column="amount", date_column="order_date")
        names = [c.name for c in checks]
        assert "not_null_order_id" in names
        assert "positive_amount" in names
        assert "valid_order_date" in names

    def test_silver_key_check_is_fail(self):
        checks = silver_standard_checks("order_id")
        key_check = next(c for c in checks if c.name == "not_null_order_id")
        assert key_check.action == QualityAction.FAIL


class TestDataQualityRunner:
    """
    These tests use PySpark in local mode.
    They are integration-style tests and require a running Spark session.
    """

    @pytest.fixture
    def spark(self):
        """Create a local SparkSession for testing."""
        try:
            from pyspark.sql import SparkSession
            return SparkSession.builder \
                .master("local[1]") \
                .appName("dbde-test") \
                .config("spark.sql.shuffle.partitions", "2") \
                .getOrCreate()
        except ImportError:
            pytest.skip("PySpark not available")

    def test_warn_action_keeps_all_rows(self, spark):
        from pyspark.sql import Row
        df = spark.createDataFrame([
            Row(order_id="1", amount=100.0),
            Row(order_id="2", amount=-5.0),   # invalid
        ])

        runner = DataQualityRunner(spark)
        valid_df, report = runner.run(
            df=df,
            table_name="test_orders",
            checks=[
                QualityCheck("positive_amount", "amount > 0", QualityAction.WARN)
            ]
        )

        # WARN keeps all rows
        assert valid_df.count() == 2

    def test_drop_action_removes_invalid_rows(self, spark):
        from pyspark.sql import Row
        df = spark.createDataFrame([
            Row(order_id="1", amount=100.0),
            Row(order_id=None, amount=50.0),   # invalid
        ])

        runner = DataQualityRunner(spark)
        valid_df, report = runner.run(
            df=df,
            table_name="test_orders",
            checks=[
                QualityCheck("not_null_id", "order_id IS NOT NULL", QualityAction.DROP)
            ]
        )

        assert valid_df.count() == 1

    def test_fail_action_raises_exception(self, spark):
        from pyspark.sql import Row
        df = spark.createDataFrame([
            Row(order_id=None, amount=100.0),  # will fail
        ])

        runner = DataQualityRunner(spark)
        with pytest.raises(ValueError, match="Quality check FAILED"):
            runner.run(
                df=df,
                table_name="test_orders",
                checks=[
                    QualityCheck("not_null_id", "order_id IS NOT NULL", QualityAction.FAIL)
                ]
            )

    def test_quality_score_perfect(self, spark):
        from pyspark.sql import Row
        df = spark.createDataFrame([
            Row(order_id="1", amount=100.0),
            Row(order_id="2", amount=200.0),
        ])

        runner = DataQualityRunner(spark)
        valid_df, report = runner.run(
            df=df,
            table_name="test",
            checks=[QualityCheck("not_null_id", "order_id IS NOT NULL", QualityAction.WARN)]
        )

        assert report.quality_score == 1.0
        assert report.passed is True

    def test_null_check(self, spark):
        from pyspark.sql import Row
        df = spark.createDataFrame([
            Row(order_id="1", customer_id=None),
            Row(order_id="2", customer_id="C1"),
        ])

        runner = DataQualityRunner(spark)
        null_counts = runner.null_check(df, ["order_id", "customer_id"])
        assert null_counts["order_id"] == 0
        assert null_counts["customer_id"] == 1

    def test_duplicate_check(self, spark):
        from pyspark.sql import Row
        df = spark.createDataFrame([
            Row(order_id="1", amount=100.0),
            Row(order_id="1", amount=100.0),  # duplicate
            Row(order_id="2", amount=200.0),
        ])

        runner = DataQualityRunner(spark)
        dupes = runner.duplicate_check(df, ["order_id"])
        assert dupes == 1
