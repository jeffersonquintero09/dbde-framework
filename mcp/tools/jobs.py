"""
MCP Tools — Databricks Jobs operations
Provides AI agents with job run/status/log access.
"""

import os
from typing import Optional
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.jobs import RunLifeCycleState, RunResultState


def _client() -> WorkspaceClient:
    return WorkspaceClient(
        host=os.environ["DATABRICKS_HOST"],
        token=os.environ["DATABRICKS_TOKEN"],
    )


def register(mcp) -> None:

    @mcp.tool(
        description=(
            "List recent Databricks job runs. "
            "Returns run ID, job name, status, and duration."
        )
    )
    def list_job_runs(
        job_name_filter: Optional[str] = None,
        limit: int = 20,
    ) -> list[dict]:
        """
        List recent job runs, optionally filtered by job name.

        Args:
            job_name_filter: Substring to filter job names (case-insensitive).
            limit: Maximum number of runs to return (default 20, max 100).
        """
        client = _client()
        limit = min(limit, 100)

        runs = []
        for run in client.jobs.list_runs(limit=limit):
            if job_name_filter and job_name_filter.lower() not in (run.run_name or "").lower():
                continue
            runs.append({
                "run_id": run.run_id,
                "job_id": run.job_id,
                "run_name": run.run_name,
                "state": str(run.state.life_cycle_state) if run.state else None,
                "result_state": str(run.state.result_state) if run.state else None,
                "start_time_ms": run.start_time,
                "duration_ms": run.execution_duration,
            })
        return runs

    @mcp.tool(
        description=(
            "Get detailed status and output for a specific Databricks job run. "
            "Useful for diagnosing failures."
        )
    )
    def get_run_status(run_id: int) -> dict:
        """
        Get status and task-level output for a job run.

        Args:
            run_id: Databricks run ID (integer).
        """
        client = _client()
        run = client.jobs.get_run(run_id=run_id)

        tasks = []
        if run.tasks:
            for t in run.tasks:
                tasks.append({
                    "task_key": t.task_key,
                    "state": str(t.state.life_cycle_state) if t.state else None,
                    "result_state": str(t.state.result_state) if t.state else None,
                    "error": t.state.state_message if t.state else None,
                    "run_page_url": t.run_page_url,
                })

        return {
            "run_id": run.run_id,
            "job_id": run.job_id,
            "run_name": run.run_name,
            "state": str(run.state.life_cycle_state) if run.state else None,
            "result_state": str(run.state.result_state) if run.state else None,
            "state_message": run.state.state_message if run.state else None,
            "run_page_url": run.run_page_url,
            "tasks": tasks,
        }

    @mcp.tool(
        description=(
            "Trigger a Databricks job run with optional parameter overrides. "
            "Returns the run ID for status tracking."
        )
    )
    def trigger_job(
        job_id: int,
        notebook_params: Optional[dict] = None,
    ) -> dict:
        """
        Trigger a job run.

        Args:
            job_id: Databricks job ID.
            notebook_params: Optional key-value pairs to override notebook widget parameters.

        Returns:
            dict with run_id and run_page_url.
        """
        client = _client()
        run = client.jobs.run_now(
            job_id=job_id,
            notebook_params=notebook_params or {},
        )
        return {
            "run_id": run.run_id,
            "message": f"Job {job_id} triggered. Track at run_id={run.run_id}.",
        }

    @mcp.tool(
        description=(
            "Get the error output / log tail for a failed task in a job run. "
            "Use to quickly diagnose pipeline failures."
        )
    )
    def get_task_error(run_id: int, task_key: str) -> dict:
        """
        Get error details for a specific task in a run.

        Args:
            run_id: Databricks run ID.
            task_key: Task key (e.g. 'transform_silver').
        """
        client = _client()
        run = client.jobs.get_run(run_id=run_id)

        if run.tasks:
            for t in run.tasks:
                if t.task_key == task_key:
                    return {
                        "task_key": t.task_key,
                        "state": str(t.state.life_cycle_state) if t.state else None,
                        "result_state": str(t.state.result_state) if t.state else None,
                        "error_message": t.state.state_message if t.state else "No error message",
                        "run_page_url": t.run_page_url,
                    }

        return {"error": f"Task '{task_key}' not found in run {run_id}"}
