"""
DBDE Framework — Data Quality Module
Provides reusable quality checks and expectation enforcement for all pipeline layers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from pyspark.sql import DataFrame
from pyspark.sql.functions import col, count, isnan, isnull, lit, sum as spark_sum

from framework.src.logging import get_logger

logger = get_logger(__name__)


class QualityAction(str, Enum):
    FAIL = "fail"          # Raise exception if check fails
    QUARANTINE = "quarantine"  # Route invalid rows to quarantine table
    WARN = "warn"          # Log warning only, do not fail
    DROP = "drop"          # Drop invalid rows silently


@dataclass
class QualityCheck:
    """Defines a single data quality expectation."""
    name: str
    expression: str                        # SQL-like expression that must evaluate to TRUE for valid rows
    action: QualityAction = QualityAction.QUARANTINE
    threshold: float = 0.0                 # Maximum allowed failure rate (0.0 = zero tolerance)
    description: str = ""


@dataclass
class QualityReport:
    """Result of a quality run."""
    table: str
    total_rows: int
    failed_checks: list[dict] = field(default_factory=list)
    quarantine_rows: int = 0
    quality_score: float = 1.0            # 1.0 = perfect, 0.0 = all rows failed
    passed: bool = True

    def summary(self) -> str:
        status = "PASS" if self.passed else "FAIL"
        return (
            f"[{status}] {self.table} | "
            f"total={self.total_rows} | "
            f"quarantined={self.quarantine_rows} | "
            f"score={self.quality_score:.4f}"
        )


class DataQualityRunner:
    """
    Runs data quality checks against a DataFrame.

    Example:
        runner = DataQualityRunner(spark, config)
        report = runner.run(
            df=df_silver,
            table_name="orders",
            checks=[
                QualityCheck("not_null_order_id", "order_id IS NOT NULL", QualityAction.FAIL),
                QualityCheck("positive_amount", "amount > 0", QualityAction.QUARANTINE),
                QualityCheck("valid_status", "status IN ('pending','confirmed')", QualityAction.WARN),
            ],
            quarantine_table="main_dev.quarantine_sales.orders_quarantine"
        )
    """

    def __init__(self, spark, config=None):
        self.spark = spark
        self.config = config

    def run(
        self,
        df: DataFrame,
        table_name: str,
        checks: list[QualityCheck],
        quarantine_table: Optional[str] = None,
    ) -> tuple[DataFrame, QualityReport]:
        """
        Execute all quality checks. Returns (valid_df, report).

        - Rows failing FAIL checks → raise exception
        - Rows failing QUARANTINE checks → sent to quarantine_table
        - Rows failing DROP checks → silently removed
        - Rows failing WARN checks → logged but kept
        """
        from pyspark.sql.functions import current_timestamp, array, struct
        from functools import reduce
        import operator

        total_rows = df.count()
        report = QualityReport(table=table_name, total_rows=total_rows)
        quarantine_rows = []
        valid_df = df

        logger.info(
            "quality_run_start",
            table=table_name,
            checks=len(checks),
            total_rows=total_rows,
        )

        for check in checks:
            valid_condition = check.expression
            invalid_condition = f"NOT ({check.expression})"

            invalid_df = df.filter(invalid_condition)
            invalid_count = invalid_df.count()
            failure_rate = invalid_count / total_rows if total_rows > 0 else 0.0

            check_result = {
                "check": check.name,
                "expression": check.expression,
                "action": check.action.value,
                "invalid_rows": invalid_count,
                "failure_rate": failure_rate,
                "threshold": check.threshold,
                "passed": failure_rate <= check.threshold,
            }

            if failure_rate > check.threshold:
                report.failed_checks.append(check_result)

                if check.action == QualityAction.FAIL:
                    msg = (
                        f"Quality check FAILED with zero tolerance: {check.name} | "
                        f"{invalid_count} rows violated '{check.expression}'"
                    )
                    logger.error("quality_check_failed", **check_result)
                    raise ValueError(msg)

                elif check.action == QualityAction.QUARANTINE:
                    tagged = invalid_df.withColumn("_qc_check", lit(check.name)) \
                                       .withColumn("_qc_expression", lit(check.expression)) \
                                       .withColumn("_qc_quarantined_at", current_timestamp())
                    quarantine_rows.append(tagged)
                    valid_df = valid_df.filter(valid_condition)
                    logger.warning("quality_quarantine", **check_result)

                elif check.action == QualityAction.DROP:
                    valid_df = valid_df.filter(valid_condition)
                    logger.warning("quality_drop", **check_result)

                elif check.action == QualityAction.WARN:
                    logger.warning("quality_warn", **check_result)

            else:
                logger.info("quality_check_passed", check=check.name, failure_rate=failure_rate)

        # Write to quarantine if needed
        if quarantine_rows and quarantine_table:
            from functools import reduce
            combined = reduce(DataFrame.union, quarantine_rows)
            combined.write.format("delta").mode("append").saveAsTable(quarantine_table)
            report.quarantine_rows = combined.count()

        # Calculate quality score
        valid_count = valid_df.count()
        report.quality_score = valid_count / total_rows if total_rows > 0 else 1.0
        report.passed = len([c for c in report.failed_checks
                             if QualityAction(c["action"]) == QualityAction.FAIL]) == 0

        logger.info("quality_run_done", **{
            "table": table_name,
            "quality_score": report.quality_score,
            "quarantine_rows": report.quarantine_rows,
            "passed": report.passed,
        })

        return valid_df, report

    def null_check(self, df: DataFrame, columns: list[str]) -> dict[str, int]:
        """Quick null count per column (useful for profiling)."""
        null_counts = {}
        for c in columns:
            null_counts[c] = df.filter(col(c).isNull() | isnan(col(c))).count()
        return null_counts

    def duplicate_check(self, df: DataFrame, key_columns: list[str]) -> int:
        """Returns number of duplicate rows based on key columns."""
        total = df.count()
        distinct = df.dropDuplicates(key_columns).count()
        return total - distinct

    def schema_check(self, df: DataFrame, expected_schema: dict[str, str]) -> list[str]:
        """
        Validates that the DataFrame has the expected columns and types.
        Returns list of violations.
        """
        actual = {f.name: f.dataType.simpleString() for f in df.schema.fields}
        violations = []

        for col_name, expected_type in expected_schema.items():
            if col_name not in actual:
                violations.append(f"Missing column: {col_name}")
            elif actual[col_name] != expected_type:
                violations.append(
                    f"Type mismatch for {col_name}: expected {expected_type}, got {actual[col_name]}"
                )

        return violations


# ── Standard check sets ───────────────────────────────────────────────────────

def bronze_standard_checks(key_column: str) -> list[QualityCheck]:
    """Standard quality checks for Bronze layer (permissive, quarantine on failure)."""
    return [
        QualityCheck(
            name=f"not_null_{key_column}",
            expression=f"{key_column} IS NOT NULL",
            action=QualityAction.QUARANTINE,
            description=f"Primary key {key_column} must not be null",
        ),
    ]


def silver_standard_checks(
    key_column: str,
    amount_column: Optional[str] = None,
    date_column: Optional[str] = None,
) -> list[QualityCheck]:
    """Standard quality checks for Silver layer (stricter, fail on key violations)."""
    checks = [
        QualityCheck(
            name=f"not_null_{key_column}",
            expression=f"{key_column} IS NOT NULL",
            action=QualityAction.FAIL,
            threshold=0.0,
            description="Primary key must not be null in Silver",
        ),
    ]

    if amount_column:
        checks.append(QualityCheck(
            name=f"positive_{amount_column}",
            expression=f"{amount_column} > 0",
            action=QualityAction.QUARANTINE,
            threshold=0.001,
            description=f"{amount_column} must be positive",
        ))

    if date_column:
        checks.append(QualityCheck(
            name=f"valid_{date_column}",
            expression=f"{date_column} >= '2000-01-01' AND {date_column} <= current_date() + INTERVAL 1 DAY",
            action=QualityAction.QUARANTINE,
            threshold=0.001,
            description=f"{date_column} must be within valid range",
        ))

    return checks
