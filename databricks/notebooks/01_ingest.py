# Databricks notebook source
# DBDE Framework — 01_ingest.py
# Layer: Bronze — Raw Ingestion via Auto Loader
# SPEC: See openspec/changes/<change-id>/specs/<feature>.md

# ─── Widgets (parameters) ─────────────────────────────────────────────────────
dbutils.widgets.text("env", "dev", "Environment")
dbutils.widgets.text("catalog", "", "Catalog (leave empty to use env default)")
dbutils.widgets.text("schema", "bronze_sales", "Bronze schema")
dbutils.widgets.text("source_path", "", "Source data path")
dbutils.widgets.text("target_table", "orders_raw", "Target bronze table")
dbutils.widgets.text("source_format", "json", "Source format (json/parquet/csv/avro)")
dbutils.widgets.text("pipeline_version", "1.0.0", "Pipeline version")

# ─── Imports ──────────────────────────────────────────────────────────────────
import sys
sys.path.insert(0, "/Workspace/dbde-framework")

from framework.src.config import FrameworkConfig
from framework.src.pipeline import PipelineOrchestrator
from framework.src.quality import DataQualityRunner, QualityCheck, QualityAction, bronze_standard_checks
from framework.src.logging import get_logger, pipeline_run

logger = get_logger("01_ingest")

# ─── Configuration ────────────────────────────────────────────────────────────
config = FrameworkConfig.from_widget(dbutils, defaults={
    "catalog": f"main_{dbutils.widgets.get('env')}",
})
config.pipeline_version = dbutils.widgets.get("pipeline_version")

source_format = dbutils.widgets.get("source_format")
target_table = dbutils.widgets.get("target_table")

logger.info("notebook_start", notebook="01_ingest",
            env=config.environment, catalog=config.catalog,
            target=config.full_table_name(target_table))

# ─── MLflow tracking ──────────────────────────────────────────────────────────
with pipeline_run(
    experiment_path=config.experiment_path,
    run_name=f"bronze_ingest_{target_table}",
    params=config.as_spark_conf(),
    tags={"layer": "bronze", "notebook": "01_ingest", "env": config.environment}
) as run:

    # ─── Ingestion ────────────────────────────────────────────────────────────
    orchestrator = PipelineOrchestrator(spark, config)

    query = orchestrator.ingest_bronze(
        target_table=target_table,
        source_format=source_format,
        read_options={
            "cloudFiles.format": source_format,
            "cloudFiles.maxFilesPerTrigger": "1000",
        }
    )

    # Wait for trigger-once batch to complete
    query.awaitTermination()

    # ─── Post-ingestion quality check ─────────────────────────────────────────
    df_bronze = spark.read.table(config.full_table_name(target_table))
    row_count = df_bronze.count()

    runner = DataQualityRunner(spark, config)
    checks = bronze_standard_checks(key_column="order_id")  # Adjust key column per feature

    # Run quality — quarantine invalid records, continue with valid
    valid_df, report = runner.run(
        df=df_bronze,
        table_name=config.full_table_name(target_table),
        checks=checks,
        quarantine_table=config.quarantine_table(target_table),
    )

    # ─── Log metrics ──────────────────────────────────────────────────────────
    run.log_metric("rows_ingested", row_count)
    run.log_metric("rows_quarantined", report.quarantine_rows)
    run.log_metric("quality_score", report.quality_score)
    run.set_tag("quality_status", "passed" if report.passed else "warned")

    logger.info("ingestion_complete",
                target=config.full_table_name(target_table),
                rows_ingested=row_count,
                rows_quarantined=report.quarantine_rows,
                quality_score=report.quality_score)

# ─── Display results ──────────────────────────────────────────────────────────
print(f"\n{'='*60}")
print(f"Bronze ingestion complete: {config.full_table_name(target_table)}")
print(f"Rows ingested: {row_count:,}")
print(f"Quality score: {report.quality_score:.4f}")
print(f"{'='*60}")
