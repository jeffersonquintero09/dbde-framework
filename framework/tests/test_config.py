"""
DBDE Framework — Unit Tests: Config Module
"""
import os
import pytest
from unittest.mock import MagicMock, patch

from framework.src.config import FrameworkConfig


class TestFrameworkConfig:

    def test_from_environment_defaults(self):
        with patch.dict(os.environ, {
            "DBDE_ENV": "dev",
            "DBDE_CATALOG": "main_dev",
            "DBDE_SCHEMA": "bronze_sales",
            "DBDE_SOURCE_PATH": "/Volumes/main_dev/raw/orders/",
            "DBDE_CHECKPOINT_PATH": "/Volumes/main_dev/checkpoints/bronze_sales",
        }):
            config = FrameworkConfig.from_environment()

        assert config.environment == "dev"
        assert config.catalog == "main_dev"
        assert config.schema == "bronze_sales"

    def test_full_table_name(self):
        config = FrameworkConfig(
            environment="dev",
            catalog="main_dev",
            schema="bronze_sales",
            source_path="/data/",
            checkpoint_path="/chk/",
            schema_location="/schema/",
        )
        assert config.full_table_name("orders_raw") == "main_dev.bronze_sales.orders_raw"

    def test_quarantine_table_bronze(self):
        config = FrameworkConfig(
            environment="dev",
            catalog="main_dev",
            schema="bronze_sales",
            source_path="/data/",
            checkpoint_path="/chk/",
            schema_location="/schema/",
        )
        result = config.quarantine_table("orders_raw")
        assert "quarantine_sales" in result
        assert result.endswith("_quarantine")

    def test_quarantine_table_silver(self):
        config = FrameworkConfig(
            environment="dev",
            catalog="main_dev",
            schema="silver_sales",
            source_path="/data/",
            checkpoint_path="/chk/",
            schema_location="/schema/",
        )
        result = config.quarantine_table("orders")
        assert "quarantine_sales" in result

    def test_as_spark_conf(self):
        config = FrameworkConfig(
            environment="prod",
            catalog="main_prod",
            schema="silver_finance",
            source_path="/Volumes/main_prod/raw/finance/",
            checkpoint_path="/Volumes/main_prod/checkpoints/silver_finance",
            schema_location="/Volumes/main_prod/schema/silver_finance",
        )
        conf = config.as_spark_conf()
        assert conf["catalog"] == "main_prod"
        assert conf["schema"] == "silver_finance"
        assert conf["environment"] == "prod"

    def test_from_widget(self):
        mock_dbutils = MagicMock()
        mock_dbutils.widgets.get.side_effect = lambda name: {
            "env": "stg",
            "catalog": "main_stg",
            "schema": "bronze_logistics",
            "source_path": "/data/stg/",
            "checkpoint_path": "/chk/stg/",
            "schema_location": "/schema/stg/",
            "experiment_path": "/mlflow/stg",
            "pipeline_name": "logistics-pipeline",
            "pipeline_version": "2.0.0",
        }.get(name, "")

        config = FrameworkConfig.from_widget(mock_dbutils)
        assert config.environment == "stg"
        assert config.catalog == "main_stg"

    def test_repr(self):
        config = FrameworkConfig(
            environment="dev",
            catalog="main_dev",
            schema="bronze_sales",
            source_path="/data/",
            checkpoint_path="/chk/",
            schema_location="/schema/",
        )
        r = repr(config)
        assert "main_dev" in r
        assert "bronze_sales" in r
