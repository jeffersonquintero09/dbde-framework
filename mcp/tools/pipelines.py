"""
MCP Tools — DLT Pipeline operations
Provides AI agents with pipeline status, update management, and event logs.
"""

import os
from typing import Optional
from databricks.sdk import WorkspaceClient


def _client() -> WorkspaceClient:
    return WorkspaceClient(
        host=os.environ["DATABRICKS_HOST"],
        token=os.environ["DATABRICKS_TOKEN"],
    )


def register(mcp) -> None:

    @mcp.tool(
        description=(
            "List all Delta Live Tables pipelines in the workspace. "
            "Returns pipeline ID, name, state, and last update time."
        )
    )
    def list_pipelines() -> list[dict]:
        """List all DLT pipelines."""
        client = _client()
        return [
            {
                "pipeline_id": p.pipeline_id,
                "name": p.name,
                "state": str(p.state),
                "creator": p.creator_user_name,
                "last_modified": p.last_modified,
            }
            for p in client.pipelines.list_pipelines()
        ]

    @mcp.tool(
        description=(
            "Get detailed status of a DLT pipeline including the latest update. "
            "Use pipeline_id returned from list_pipelines."
        )
    )
    def get_pipeline_status(pipeline_id: str) -> dict:
        """
        Get status and latest update info for a pipeline.

        Args:
            pipeline_id: DLT pipeline ID (UUID string).
        """
        client = _client()
        p = client.pipelines.get(pipeline_id=pipeline_id)

        latest_update = None
        if p.latest_updates:
            u = p.latest_updates[0]
            latest_update = {
                "update_id": u.update_id,
                "state": str(u.state),
                "creation_time": u.creation_time,
                "full_refresh": u.full_refresh,
            }

        return {
            "pipeline_id": p.pipeline_id,
            "name": p.name,
            "state": str(p.state),
            "catalog": p.catalog,
            "target": p.target,
            "last_modified": p.last_modified,
            "latest_update": latest_update,
        }

    @mcp.tool(
        description=(
            "Start a DLT pipeline update (incremental or full refresh). "
            "Returns the update ID to track progress."
        )
    )
    def start_pipeline_update(
        pipeline_id: str,
        full_refresh: bool = False,
    ) -> dict:
        """
        Trigger a pipeline update.

        Args:
            pipeline_id: DLT pipeline ID.
            full_refresh: If True, performs a full refresh (reprocesses all data). Default False.
        """
        client = _client()
        update = client.pipelines.start_update(
            pipeline_id=pipeline_id,
            full_refresh=full_refresh,
        )
        return {
            "pipeline_id": pipeline_id,
            "update_id": update.update_id,
            "full_refresh": full_refresh,
            "message": "Pipeline update started.",
        }

    @mcp.tool(
        description=(
            "Get recent events from a DLT pipeline update. "
            "Useful for debugging failures or tracking progress."
        )
    )
    def get_pipeline_events(
        pipeline_id: str,
        max_events: int = 20,
        level_filter: Optional[str] = None,
    ) -> list[dict]:
        """
        Fetch recent pipeline events.

        Args:
            pipeline_id: DLT pipeline ID.
            max_events: Max number of events to return (default 20).
            level_filter: Filter by severity: 'ERROR', 'WARN', 'INFO', or None for all.
        """
        client = _client()
        max_events = min(max_events, 100)

        events = []
        for event in client.pipelines.list_pipeline_events(
            pipeline_id=pipeline_id,
        ):
            if level_filter and str(event.level) != level_filter:
                continue
            events.append({
                "id": event.id,
                "timestamp": event.timestamp,
                "level": str(event.level),
                "message": event.message,
                "event_type": event.event_type,
                "maturity_level": str(event.maturity_level),
            })
            if len(events) >= max_events:
                break

        return events
