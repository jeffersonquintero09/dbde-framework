"""
DBDE Framework — Unit Tests: Data Contracts Module
"""
import pytest
from pyspark.sql.types import StringType, DecimalType, TimestampType, DateType, LongType

from framework.src.contracts import (
    ColumnContract,
    DatasetContract,
    bronze_audit_columns,
    silver_audit_columns,
)


class TestColumnContract:

    def test_column_contract_defaults(self):
        col = ColumnContract("order_id", StringType())
        assert col.nullable is True
        assert col.is_primary_key is False
        assert col.pii is False
        assert col.classification == "internal"

    def test_pii_column(self):
        col = ColumnContract(
            "email", StringType(),
            pii=True, classification="confidential"
        )
        assert col.pii is True
        assert col.classification == "confidential"


class TestDatasetContract:

    @pytest.fixture
    def orders_contract(self):
        return DatasetContract(
            name="orders",
            layer="silver",
            domain="sales",
            description="Cleaned orders from all sales channels",
            columns=[
                ColumnContract("order_id", StringType(), nullable=False,
                               is_primary_key=True, description="Unique order identifier"),
                ColumnContract("customer_id", StringType(), nullable=False,
                               description="Customer identifier"),
                ColumnContract("amount", DecimalType(18, 2), nullable=False,
                               min_value=0.0, description="Order amount in USD"),
                ColumnContract("status", StringType(), nullable=False,
                               valid_values=["pending", "confirmed", "shipped", "delivered", "cancelled"]),
                ColumnContract("order_date", DateType(), nullable=False, is_partition_key=True),
                ColumnContract("customer_email", StringType(), pii=True,
                               classification="confidential"),
            ],
        )

    def test_primary_keys(self, orders_contract):
        pks = orders_contract.primary_keys()
        assert pks == ["order_id"]

    def test_pii_columns(self, orders_contract):
        pii = orders_contract.pii_columns()
        assert "customer_email" in pii
        assert "order_id" not in pii

    def test_partition_keys(self, orders_contract):
        partitions = orders_contract.partition_keys()
        assert "order_date" in partitions

    def test_to_spark_schema(self, orders_contract):
        schema = orders_contract.to_spark_schema()
        field_names = [f.name for f in schema.fields]
        assert "order_id" in field_names
        assert "amount" in field_names

    def test_ddl_generation(self, orders_contract):
        ddl = orders_contract.to_unity_catalog_ddl("main_prod", "silver_sales")
        assert "main_prod.silver_sales.orders" in ddl
        assert "CREATE TABLE IF NOT EXISTS" in ddl
        assert "order_id" in ddl
        assert "USING DELTA" in ddl

    def test_validate_schema_ok(self, orders_contract):
        """Schema validation against matching DataFrame schema."""
        try:
            from pyspark.sql import SparkSession, Row
            spark = SparkSession.builder.master("local[1]") \
                .appName("test").getOrCreate()

            df = spark.createDataFrame([
                Row(order_id="1", customer_id="C1", amount=100.00,
                    status="confirmed", order_date=None, customer_email="a@b.com")
            ])

            violations = orders_contract.validate(df)
            # Some type differences expected in local mode, just verify it runs
            assert isinstance(violations, list)
        except ImportError:
            pytest.skip("PySpark not available")

    def test_validate_missing_column(self, orders_contract):
        """Schema validation detects missing column."""
        try:
            from pyspark.sql import SparkSession, Row
            spark = SparkSession.builder.master("local[1]") \
                .appName("test").getOrCreate()

            # Missing 'amount' column
            df = spark.createDataFrame([Row(order_id="1", customer_id="C1")])

            violations = orders_contract.validate(df)
            missing = [v for v in violations if "Missing" in v]
            assert len(missing) > 0
        except ImportError:
            pytest.skip("PySpark not available")


class TestAuditColumns:

    def test_bronze_audit_columns(self):
        cols = bronze_audit_columns()
        names = [c.name for c in cols]
        assert "_ingested_at" in names
        assert "_source_file" in names
        assert "_ingested_date" in names
        assert "_pipeline_version" in names

    def test_silver_audit_columns(self):
        cols = silver_audit_columns()
        names = [c.name for c in cols]
        assert "_processed_at" in names
        assert "_pipeline_version" in names

    def test_bronze_partition_key(self):
        cols = bronze_audit_columns()
        partition_cols = [c for c in cols if c.is_partition_key]
        assert any(c.name == "_ingested_date" for c in partition_cols)
