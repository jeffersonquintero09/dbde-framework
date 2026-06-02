"""
DBDE Framework — Configuration Module
Centralizes all environment-specific configuration.
Never hardcode values; always read from environment or Databricks secrets.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FrameworkConfig:
    """
    Central configuration object for DBDE Framework pipelines.

    Usage:
        config = FrameworkConfig.from_environment()
        config = FrameworkConfig.from_widget(dbutils)
    """

    # Databricks workspace
    environment: str                     # dev | stg | prod
    catalog: str                         # Unity Catalog catalog name
    schema: str                          # Target schema (bronze_<domain>, silver_<domain>, etc.)

    # Storage paths (use Volumes when possible)
    source_path: str                     # Source data path (S3, ADLS, GCS, or DBFS Volume)
    checkpoint_path: str                 # Streaming checkpoint location
    schema_location: str                 # Auto Loader schema inference location

    # Observability
    experiment_path: str = "/dbde-framework/default"  # MLflow experiment
    pipeline_name: str = "dbde-pipeline"
    pipeline_version: str = "1.0.0"

    # Quality thresholds
    max_null_rate: float = 0.01          # Maximum allowed null rate per column
    max_duplicate_rate: float = 0.001    # Maximum allowed duplicate rate per key

    # Runtime options
    enable_quarantine: bool = True       # Route invalid records to quarantine table
    enable_cdf: bool = True             # Enable Change Data Feed on target tables
    merge_schema: bool = False           # Allow schema evolution on writes

    # Extra parameters (passed through from widget or job params)
    extra: dict = field(default_factory=dict)

    # ── Factory methods ───────────────────────────────────────────────────────

    @classmethod
    def from_environment(cls) -> "FrameworkConfig":
        """
        Load configuration from environment variables.
        Required env vars: DBDE_ENV, DBDE_CATALOG, DBDE_SCHEMA,
                           DBDE_SOURCE_PATH, DBDE_CHECKPOINT_PATH
        """
        env = os.environ.get("DBDE_ENV", "dev")
        catalog = os.environ.get("DBDE_CATALOG", f"main_{env}")
        schema = os.environ.get("DBDE_SCHEMA", "bronze_default")

        return cls(
            environment=env,
            catalog=catalog,
            schema=schema,
            source_path=os.environ.get("DBDE_SOURCE_PATH", ""),
            checkpoint_path=os.environ.get(
                "DBDE_CHECKPOINT_PATH",
                f"/Volumes/{catalog}/checkpoints/{schema}"
            ),
            schema_location=os.environ.get(
                "DBDE_SCHEMA_LOCATION",
                f"/Volumes/{catalog}/schema/{schema}"
            ),
            experiment_path=os.environ.get("DBDE_EXPERIMENT_PATH", f"/dbde-framework/{schema}"),
            pipeline_name=os.environ.get("DBDE_PIPELINE_NAME", "dbde-pipeline"),
            pipeline_version=os.environ.get("DBDE_PIPELINE_VERSION", "1.0.0"),
            max_null_rate=float(os.environ.get("DBDE_MAX_NULL_RATE", "0.01")),
            max_duplicate_rate=float(os.environ.get("DBDE_MAX_DUPLICATE_RATE", "0.001")),
            enable_quarantine=os.environ.get("DBDE_ENABLE_QUARANTINE", "true").lower() == "true",
            enable_cdf=os.environ.get("DBDE_ENABLE_CDF", "true").lower() == "true",
        )

    @classmethod
    def from_widget(cls, dbutils, defaults: Optional[dict] = None) -> "FrameworkConfig":
        """
        Load configuration from Databricks notebook widgets.
        Expected widgets: env, catalog, schema, source_path
        """
        defaults = defaults or {}

        def get_widget(name: str, default: str = "") -> str:
            try:
                return dbutils.widgets.get(name)
            except Exception:
                return defaults.get(name, default)

        env = get_widget("env", "dev")
        catalog = get_widget("catalog", f"main_{env}")
        schema = get_widget("schema", "bronze_default")

        return cls(
            environment=env,
            catalog=catalog,
            schema=schema,
            source_path=get_widget("source_path", ""),
            checkpoint_path=get_widget(
                "checkpoint_path",
                f"/Volumes/{catalog}/checkpoints/{schema}"
            ),
            schema_location=get_widget(
                "schema_location",
                f"/Volumes/{catalog}/schema/{schema}"
            ),
            experiment_path=get_widget("experiment_path", f"/dbde-framework/{schema}"),
            pipeline_name=get_widget("pipeline_name", "dbde-pipeline"),
            pipeline_version=get_widget("pipeline_version", "1.0.0"),
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def full_table_name(self, table: str) -> str:
        """Returns fully-qualified Unity Catalog table name."""
        return f"{self.catalog}.{self.schema}.{table}"

    def quarantine_table(self, table: str) -> str:
        """Returns quarantine table name for a given table."""
        quarantine_schema = self.schema.replace("bronze_", "quarantine_") \
                                       .replace("silver_", "quarantine_") \
                                       .replace("gold_", "quarantine_")
        return f"{self.catalog}.{quarantine_schema}.{table}_quarantine"

    def as_spark_conf(self) -> dict:
        """Returns config as Spark conf dict (for DLT pipelines)."""
        return {
            "catalog": self.catalog,
            "schema": self.schema,
            "source_path": self.source_path,
            "checkpoint_path": self.checkpoint_path,
            "schema_location": self.schema_location,
            "environment": self.environment,
            "pipeline_version": self.pipeline_version,
        }

    def __repr__(self) -> str:
        return (
            f"FrameworkConfig(env={self.environment!r}, "
            f"catalog={self.catalog!r}, schema={self.schema!r})"
        )
