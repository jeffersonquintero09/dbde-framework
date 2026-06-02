# Databricks notebook source
# DBDE Framework — 03_validate.py
# Layer: Cross-layer quality validation and reporting
# SPEC: See openspec/changes/<change-id>/testing.md

# ─── Widgets ──────────────────────────────────────────────────────────────────
dbutils.widgets.text("env", "dev", "Environment")
dbutils.widgets.text("catalog", "", "Catalog")
dbutils.widgets.text("domain", "sales", "Business domain")
dbutils.widgets.text("feature", "orders", "Feature / entity name")
dbutils.widgets.text("fail_on_error", "true", "Fail notebook on quality error")

# ─── Imports ──────────────────────────────────────────────────────────────────
import sys
sys.path.insert(0, "/Workspace/dbde-framework")

from pyspark.sql.functions import col, count, countDistinct, max as spark_max, min as spark_min

from framework.src.logging import get_logger, pipeline_run
from framework.src.quality import DataQualityRunner, QualityCheck, QualityAction

logger = get_logger("03_validate")

# ─── Configuration ────────────────────────────────────────────────────────────
env = dbutils.widgets.get("env")
catalog = dbutils.widgets.get("catalog") or f"main_{env}"
domain = dbutils.widgets.get("domain")
feature = dbutils.widgets.get("feature")
fail_on_error = dbutils.widgets.get("fail_on_error").lower() == "true"

bronze_table = f"{catalog}.bronze_{domain}.{feature}_raw"
silver_table = f"{catalog}.silver_{domain}.{feature}"

logger.info("notebook_start", notebook="03_validate",
            bronze=bronze_table, silver=silver_table)


# ─── Helper functions ─────────────────────────────────────────────────────────

def profile_table(table_name: str, label: str) -> dict:
    """Generate a basic profile of the table."""
    df = spark.read.table(table_name)
    total = df.count()
    profile = {"table": table_name, "label": label, "total_rows": total}
    logger.info("table_profile", **profile)
    return {**profile, "df": df}


def check_row_count_consistency(bronze_count: int, silver_count: int,
                                 quarantine_count: int) -> bool:
    """Verify bronze ≈ silver + quarantine (no silent data loss)."""
    expected = silver_count + quarantine_count
    tolerance = 0.001  # 0.1% tolerance for timing differences
    delta = abs(bronze_count - expected) / max(bronze_count, 1)
    passed = delta <= tolerance
    logger.info("row_count_consistency",
                bronze=bronze_count, silver=silver_count,
                quarantine=quarantine_count, delta=delta, passed=passed)
    return passed


# ─── MLflow tracking ──────────────────────────────────────────────────────────
with pipeline_run(
    experiment_path=f"/dbde-framework/{domain}",
    run_name=f"validate_{feature}",
    params={"catalog": catalog, "domain": domain, "feature": feature, "env": env},
    tags={"layer": "validation", "notebook": "03_validate", "env": env}
) as run:

    validation_results = {}

    # ─── Bronze profiling ──────────────────────────────────────────────────────
    bronze_profile = profile_table(bronze_table, "bronze")
    bronze_df = bronze_profile["df"]
    bronze_count = bronze_profile["total_rows"]

    # ─── Silver profiling ──────────────────────────────────────────────────────
    silver_profile = profile_table(silver_table, "silver")
    silver_df = silver_profile["df"]
    silver_count = silver_profile["total_rows"]

    # ─── Quarantine count ──────────────────────────────────────────────────────
    quarantine_table = f"{catalog}.quarantine_{domain}.{feature}_quarantine"
    try:
        quarantine_count = spark.read.table(quarantine_table).count()
    except Exception:
        quarantine_count = 0
        logger.warning("quarantine_not_found", table=quarantine_table)

    # ─── Consistency check ────────────────────────────────────────────────────
    consistency_ok = check_row_count_consistency(bronze_count, silver_count, quarantine_count)
    validation_results["row_count_consistency"] = consistency_ok

    # ─── Silver quality checks ────────────────────────────────────────────────
    runner = DataQualityRunner(spark)

    silver_checks = [
        QualityCheck("not_null_primary_key", f"{feature}_id IS NOT NULL",
                     action=QualityAction.WARN),
        QualityCheck("no_negative_amounts", "amount >= 0",
                     action=QualityAction.WARN),
        QualityCheck("valid_processed_at", "_processed_at IS NOT NULL",
                     action=QualityAction.WARN),
    ]

    _, silver_report = runner.run(
        df=silver_df,
        table_name=silver_table,
        checks=silver_checks,
    )

    validation_results["silver_quality"] = silver_report.passed
    validation_results["silver_quality_score"] = silver_report.quality_score

    # ─── Data freshness check ─────────────────────────────────────────────────
    freshness = silver_df.select(
        spark_max("_processed_at").alias("latest"),
        spark_min("_processed_at").alias("earliest")
    ).collect()[0]

    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if freshness["latest"]:
        age_hours = (now - freshness["latest"]).total_seconds() / 3600
        freshness_ok = age_hours <= 2.0  # SLA: data must be < 2 hours old
        validation_results["data_freshness_ok"] = freshness_ok
        run.log_metric("data_age_hours", round(age_hours, 2))
        logger.info("freshness_check",
                    latest_record=str(freshness["latest"]),
                    age_hours=round(age_hours, 2),
                    sla_ok=freshness_ok)

    # ─── Log all metrics ──────────────────────────────────────────────────────
    run.log_metric("bronze_row_count", bronze_count)
    run.log_metric("silver_row_count", silver_count)
    run.log_metric("quarantine_row_count", quarantine_count)
    run.log_metric("silver_quality_score", silver_report.quality_score)
    run.set_tag("row_count_consistent", str(consistency_ok))
    run.set_tag("silver_quality_passed", str(silver_report.passed))

    all_passed = all(validation_results.values())
    run.set_tag("overall_validation", "passed" if all_passed else "failed")

    # ─── Fail if required ─────────────────────────────────────────────────────
    if not all_passed and fail_on_error:
        failed = [k for k, v in validation_results.items() if not v]
        raise RuntimeError(f"Validation FAILED for: {failed}")

# ─── Display summary ──────────────────────────────────────────────────────────
print(f"\n{'='*60}")
print(f"Validation Report: {feature} ({env})")
print(f"{'─'*60}")
print(f"Bronze rows:      {bronze_count:>12,}")
print(f"Silver rows:      {silver_count:>12,}")
print(f"Quarantine rows:  {quarantine_count:>12,}")
print(f"Quality score:    {silver_report.quality_score:>12.4f}")
print(f"{'─'*60}")
for check_name, result in validation_results.items():
    status = "✓ PASS" if result else "✗ FAIL"
    print(f"  {status}  {check_name}")
print(f"{'='*60}")
