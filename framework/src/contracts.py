"""
DBDE Framework — Data Contracts Module
Defines schema contracts, validation helpers, and data agreements between pipeline layers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from pyspark.sql import DataFrame
from pyspark.sql.types import (
    DataType,
    DateType,
    DecimalType,
    DoubleType,
    FloatType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)


# ── Column contract ────────────────────────────────────────────────────────────

@dataclass
class ColumnContract:
    """Defines the contract for a single column in a dataset."""
    name: str
    data_type: DataType
    nullable: bool = True
    description: str = ""
    is_primary_key: bool = False
    is_partition_key: bool = False
    pii: bool = False
    classification: str = "internal"  # public | internal | confidential | restricted
    default_value: Optional[str] = None
    valid_values: Optional[list] = None   # If set, column must be one of these values
    min_value: Optional[float] = None
    max_value: Optional[float] = None


# ── Dataset contract ───────────────────────────────────────────────────────────

@dataclass
class DatasetContract:
    """
    Defines the full contract for a dataset (table) in the medallion architecture.

    Usage:
        contract = DatasetContract(
            name="orders",
            layer="silver",
            domain="sales",
            columns=[
                ColumnContract("order_id", StringType(), nullable=False, is_primary_key=True),
                ColumnContract("amount", DecimalType(18, 2), nullable=False, min_value=0.0),
                ColumnContract("status", StringType(), valid_values=["pending", "confirmed"]),
                ColumnContract("customer_email", StringType(), pii=True, classification="confidential"),
            ]
        )
        schema = contract.to_spark_schema()
        violations = contract.validate(df)
    """

    name: str
    layer: str                        # bronze | silver | gold | quarantine
    domain: str                       # Business domain (sales, finance, logistics, etc.)
    columns: list[ColumnContract] = field(default_factory=list)
    description: str = ""
    partition_by: list[str] = field(default_factory=list)
    sla_latency_minutes: int = 60    # Maximum allowed data latency in minutes
    owner: str = "data-engineering"
    tags: dict = field(default_factory=dict)

    # ── Schema ─────────────────────────────────────────────────────────────────

    def to_spark_schema(self) -> StructType:
        """Generate a Spark StructType from this contract."""
        return StructType([
            StructField(col.name, col.data_type, col.nullable, metadata={
                "description": col.description,
                "pii": str(col.pii),
                "classification": col.classification,
            })
            for col in self.columns
        ])

    def primary_keys(self) -> list[str]:
        """Return list of primary key column names."""
        return [c.name for c in self.columns if c.is_primary_key]

    def partition_keys(self) -> list[str]:
        """Return list of partition key column names."""
        return [c.name for c in self.columns if c.is_partition_key] or self.partition_by

    def pii_columns(self) -> list[str]:
        """Return list of PII column names."""
        return [c.name for c in self.columns if c.pii]

    # ── Validation ─────────────────────────────────────────────────────────────

    def validate(self, df: DataFrame) -> list[str]:
        """
        Validate a DataFrame against this contract.
        Returns list of violations (empty = valid).
        """
        violations = []
        actual_fields = {f.name: f for f in df.schema.fields}

        for col_contract in self.columns:
            col_name = col_contract.name

            # Check column existence
            if col_name not in actual_fields:
                violations.append(f"Missing column: '{col_name}'")
                continue

            actual_field = actual_fields[col_name]

            # Check nullability (only if not nullable in contract but is in df)
            if not col_contract.nullable and actual_field.nullable:
                violations.append(
                    f"Nullability mismatch for '{col_name}': contract=NOT NULL, actual=NULLABLE"
                )

            # Check data type compatibility
            expected_type = col_contract.data_type.simpleString()
            actual_type = actual_field.dataType.simpleString()
            if not _types_compatible(expected_type, actual_type):
                violations.append(
                    f"Type mismatch for '{col_name}': expected={expected_type}, actual={actual_type}"
                )

        return violations

    def validate_values(self, df: DataFrame, sample_size: int = 1000) -> list[str]:
        """
        Validate actual data values against contract constraints.
        Returns list of violations.
        """
        from pyspark.sql.functions import col as spark_col
        violations = []
        sample = df.limit(sample_size)

        for col_contract in self.columns:
            col_name = col_contract.name
            if col_name not in [f.name for f in df.schema.fields]:
                continue

            # Check valid_values constraint
            if col_contract.valid_values:
                invalid = sample.filter(
                    ~spark_col(col_name).isin(col_contract.valid_values) &
                    spark_col(col_name).isNotNull()
                )
                if invalid.count() > 0:
                    violations.append(
                        f"'{col_name}' has values outside {col_contract.valid_values}"
                    )

            # Check min/max constraints
            if col_contract.min_value is not None:
                below_min = sample.filter(spark_col(col_name) < col_contract.min_value)
                if below_min.count() > 0:
                    violations.append(
                        f"'{col_name}' has values below minimum {col_contract.min_value}"
                    )

            if col_contract.max_value is not None:
                above_max = sample.filter(spark_col(col_name) > col_contract.max_value)
                if above_max.count() > 0:
                    violations.append(
                        f"'{col_name}' has values above maximum {col_contract.max_value}"
                    )

        return violations

    def to_unity_catalog_ddl(self, catalog: str, schema: str) -> str:
        """Generate Unity Catalog CREATE TABLE DDL from this contract."""
        cols_ddl = []
        for c in self.columns:
            type_str = c.data_type.simpleString().upper()
            null_str = "" if c.nullable else " NOT NULL"
            comment = f" COMMENT '{c.description}'" if c.description else ""
            cols_ddl.append(f"  {c.name} {type_str}{null_str}{comment}")

        cols_section = ",\n".join(cols_ddl)
        table_ref = f"{catalog}.{schema}.{self.name}"
        comment = f"\nCOMMENT '{self.description}'" if self.description else ""

        partition_clause = ""
        partition_keys = self.partition_keys()
        if partition_keys:
            partition_clause = f"\nPARTITIONED BY ({', '.join(partition_keys)})"

        tags_clause = ""
        if self.tags:
            tag_pairs = ", ".join([f"'{k}' = '{v}'" for k, v in self.tags.items()])
            tags_clause = f"\nWITH TAGS ({tag_pairs})"

        return (
            f"CREATE TABLE IF NOT EXISTS {table_ref} (\n"
            f"{cols_section}\n"
            f") USING DELTA{comment}{partition_clause}{tags_clause};"
        )


# ── Standard audit columns ─────────────────────────────────────────────────────

def bronze_audit_columns() -> list[ColumnContract]:
    """Standard audit columns added to all Bronze tables."""
    return [
        ColumnContract(
            "_ingested_at", TimestampType(), nullable=False,
            description="Timestamp when the record was ingested into the lakehouse"
        ),
        ColumnContract(
            "_source_file", StringType(), nullable=False,
            description="Source file path that contained this record"
        ),
        ColumnContract(
            "_ingested_date", DateType(), nullable=False, is_partition_key=True,
            description="Partition date derived from _ingested_at"
        ),
        ColumnContract(
            "_pipeline_version", StringType(), nullable=False,
            description="Version of the pipeline that ingested this record"
        ),
    ]


def silver_audit_columns() -> list[ColumnContract]:
    """Standard audit columns added to all Silver tables."""
    return [
        ColumnContract(
            "_processed_at", TimestampType(), nullable=False,
            description="Timestamp when the record was processed into Silver"
        ),
        ColumnContract(
            "_pipeline_version", StringType(), nullable=False,
            description="Version of the pipeline that processed this record"
        ),
    ]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _types_compatible(expected: str, actual: str) -> bool:
    """Check if two Spark type strings are compatible (accounting for aliases)."""
    numeric_types = {"int", "integer", "long", "bigint", "float", "double", "decimal"}
    if expected == actual:
        return True
    # Allow numeric type widening
    if any(t in expected.lower() for t in numeric_types) and \
       any(t in actual.lower() for t in numeric_types):
        return True
    return False
