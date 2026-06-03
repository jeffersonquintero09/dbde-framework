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


# ── Agent Run-Log for Cross-Session Traceability ──────────────────────────────

from datetime import datetime, timezone
from pathlib import Path


class RunLogger:
    """
    Append-only logger for agent execution traceability.

    Each agent execution appends a structured entry to
    openspec/changes/<change-id>/run-log.md for cross-session audit.

    Usage:
        logger = RunLogger("openspec/changes/20260602-orders-bronze")
        run = logger.start_run(
            agent="Claude Code", model="claude-opus-4-5", ide="VS Code",
            phase="sdd-propose", commands=["/sdd:propose orders-bronze"],
        )
        run.log_file_created("openspec/changes/20260602-orders-bronze/proposal.md")
        run.log_decision("Scope limited to Bronze only")
        run.complete("success")
    """

    def __init__(self, change_path: str | Path):
        self.change_path = Path(change_path)
        self.change_path.mkdir(parents=True, exist_ok=True)
        self._log_path = self.change_path / "run-log.md"
        self._run_count = self._count_runs()

    def _count_runs(self) -> int:
        if not self._log_path.exists():
            return 0
        content = self._log_path.read_text(encoding="utf-8")
        return content.count("## Run #")

    def start_run(
        self,
        agent: str,
        model: str,
        ide: str,
        phase: str,
        commands: list[str] | None = None,
    ) -> "_AgentRun":
        self._run_count += 1
        return _AgentRun(
            log_path=self._log_path,
            run_number=self._run_count,
            agent=agent,
            model=model,
            ide=ide,
            phase=phase,
            commands=commands or [],
        )


class _AgentRun:
    """A single agent execution run. Appends to run-log.md on complete()."""

    def __init__(
        self, log_path: Path, run_number: int, agent: str, model: str,
        ide: str, phase: str, commands: list[str],
    ):
        self._log_path = log_path
        self._run_number = run_number
        self._agent = agent
        self._model = model
        self._ide = ide
        self._phase = phase
        self._commands = commands
        self._files_created: list[str] = []
        self._files_modified: list[str] = []
        self._files_deleted: list[str] = []
        self._decisions: list[str] = []
        self._tool_calls: list[str] = []
        self._timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    def log_file_created(self, path: str) -> None:
        self._files_created.append(path)

    def log_file_modified(self, path: str) -> None:
        self._files_modified.append(path)

    def log_file_deleted(self, path: str) -> None:
        self._files_deleted.append(path)

    def log_decision(self, decision: str) -> None:
        self._decisions.append(decision)

    def log_tool_call(self, tool: str, detail: str = "") -> None:
        entry = f"{tool}" if not detail else f"{tool} ({detail})"
        self._tool_calls.append(entry)

    def complete(self, status: str = "success", error: str = "") -> None:
        status_icon = {"success": "✅", "failed": "❌", "partial": "⚠️"}.get(status, "❓")

        entry = f"""
## Run #{self._run_number} — {self._timestamp}

| Field | Value |
|---|---|
| **Agent** | {self._agent} ({self._model}) |
| **IDE** | {self._ide} |
| **Phase** | {self._phase} |
| **Commands used** | {", ".join(self._commands) if self._commands else "—"} |
| **Tools called** | {", ".join(self._tool_calls) if self._tool_calls else "—"} |
| **Files created** | {", ".join(self._files_created) if self._files_created else "—"} |
| **Files modified** | {", ".join(self._files_modified) if self._files_modified else "—"} |
| **Files deleted** | {", ".join(self._files_deleted) if self._files_deleted else "—"} |
| **Decisions made** | {"; ".join(self._decisions) if self._decisions else "—"} |
| **Result** | {status_icon} {status}{f" — {error}" if error else ""} |
"""

        with open(self._log_path, "a", encoding="utf-8") as f:
            f.write(entry)
