"""
DBDE Framework — Logging & Observability Module
Provides structured logging with MLflow integration for pipeline traceability.
"""
from __future__ import annotations

import json
import logging
import time
from contextlib import contextmanager
from typing import Any, Optional


def get_logger(name: str) -> "DBDELogger":
    """Get a structured logger for the given module name."""
    return DBDELogger(name)


class DBDELogger:
    """
    Structured logger that emits JSON-compatible log lines and optionally
    forwards metrics to MLflow.

    Usage:
        logger = get_logger(__name__)
        logger.info("pipeline_start", feature="orders", layer="bronze")
        logger.warning("quality_warn", check="not_null_id", failure_rate=0.002)
        logger.error("pipeline_failed", error=str(e))
    """

    def __init__(self, name: str):
        self._logger = logging.getLogger(name)
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)
            self._logger.setLevel(logging.DEBUG)
        self._mlflow_run = None

    def _format(self, level: str, event: str, **kwargs: Any) -> str:
        payload = {"level": level, "event": event, **kwargs}
        return json.dumps(payload, default=str)

    def debug(self, event: str, **kwargs: Any) -> None:
        self._logger.debug(self._format("DEBUG", event, **kwargs))

    def info(self, event: str, **kwargs: Any) -> None:
        self._logger.info(self._format("INFO", event, **kwargs))

    def warning(self, event: str, **kwargs: Any) -> None:
        self._logger.warning(self._format("WARNING", event, **kwargs))

    def error(self, event: str, **kwargs: Any) -> None:
        self._logger.error(self._format("ERROR", event, **kwargs))

    def log_metric(self, key: str, value: float, step: Optional[int] = None) -> None:
        """Log a metric to MLflow if an active run exists."""
        try:
            import mlflow
            mlflow.log_metric(key, value, step=step)
        except Exception:
            pass  # MLflow not available or no active run
        self.info("metric", key=key, value=value)

    def log_params(self, params: dict) -> None:
        """Log parameters to MLflow if an active run exists."""
        try:
            import mlflow
            mlflow.log_params(params)
        except Exception:
            pass
        self.info("params_logged", **params)

    def log_artifact(self, path: str) -> None:
        """Log a file artifact to MLflow."""
        try:
            import mlflow
            mlflow.log_artifact(path)
        except Exception:
            pass
        self.info("artifact_logged", path=path)


@contextmanager
def pipeline_run(
    experiment_path: str,
    run_name: str,
    params: Optional[dict] = None,
    tags: Optional[dict] = None,
):
    """
    Context manager for MLflow pipeline run tracking.

    Usage:
        with pipeline_run("/dbde-framework/orders", "bronze_ingestion", params={"catalog": "main_dev"}) as run:
            # do work
            run.log_metric("rows_ingested", 10000)
    """
    logger = get_logger("pipeline_run")

    try:
        import mlflow

        mlflow.set_experiment(experiment_path)
        with mlflow.start_run(run_name=run_name) as mlflow_run:
            if params:
                mlflow.log_params(params)
            if tags:
                mlflow.set_tags(tags)

            run_logger = _RunLogger(mlflow_run, logger)
            start_time = time.time()

            logger.info("pipeline_run_start", run_name=run_name, experiment=experiment_path)
            try:
                yield run_logger
                duration = time.time() - start_time
                mlflow.log_metric("duration_seconds", duration)
                mlflow.set_tag("status", "succeeded")
                logger.info("pipeline_run_success", run_name=run_name, duration_s=round(duration, 2))
            except Exception as e:
                duration = time.time() - start_time
                mlflow.log_metric("duration_seconds", duration)
                mlflow.set_tag("status", "failed")
                mlflow.set_tag("error", str(e)[:250])
                logger.error("pipeline_run_failed", run_name=run_name, error=str(e))
                raise

    except ImportError:
        # MLflow not available — run without tracking
        logger.warning("mlflow_not_available", message="Running without MLflow tracking")
        run_logger = _NoOpRunLogger(logger)
        start_time = time.time()
        try:
            yield run_logger
            logger.info("pipeline_run_success", run_name=run_name,
                       duration_s=round(time.time() - start_time, 2))
        except Exception as e:
            logger.error("pipeline_run_failed", run_name=run_name, error=str(e))
            raise


class _RunLogger:
    """Logger that delegates to both MLflow and DBDELogger."""

    def __init__(self, mlflow_run, logger: DBDELogger):
        self._run = mlflow_run
        self._logger = logger

    def log_metric(self, key: str, value: float, step: Optional[int] = None) -> None:
        import mlflow
        mlflow.log_metric(key, value, step=step)
        self._logger.info("metric", key=key, value=value)

    def log_params(self, params: dict) -> None:
        import mlflow
        mlflow.log_params(params)

    def log_artifact(self, path: str) -> None:
        import mlflow
        mlflow.log_artifact(path)

    def set_tag(self, key: str, value: str) -> None:
        import mlflow
        mlflow.set_tag(key, value)

    @property
    def run_id(self) -> str:
        return self._run.info.run_id


class _NoOpRunLogger:
    """No-op run logger when MLflow is not available."""

    def __init__(self, logger: DBDELogger):
        self._logger = logger

    def log_metric(self, key: str, value: float, step: Optional[int] = None) -> None:
        self._logger.info("metric", key=key, value=value)

    def log_params(self, params: dict) -> None:
        self._logger.info("params", **params)

    def log_artifact(self, path: str) -> None:
        self._logger.info("artifact", path=path)

    def set_tag(self, key: str, value: str) -> None:
        self._logger.info("tag", key=key, value=value)

    @property
    def run_id(self) -> str:
        return "no-mlflow-run"
