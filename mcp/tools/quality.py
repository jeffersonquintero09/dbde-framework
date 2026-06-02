"""
MCP Tools — Data Quality monitoring
Provides AI agents with quality metrics and quarantine inspection.
"""

import os
from typing import Optional
from databricks.sdk import WorkspaceClient


def _client() -> WorkspaceClient:
    return WorkspaceClient(
        host=os.environ["DATABRICKS_HOST"],
        token=os.environ["DATABRICKS_TOKEN"],
    )


def _sql(statement: str, warehouse_id: Optional[str] = None) -> list[dict]:
    """Execute SQL via Databricks SQL and return rows as list of dicts."""
    client = _client()
    wh_id = warehouse_id or os.environ["DATABRICKS_SQL_WAREHOUSE_ID"]
    result = client.statement_execution.execute_statement(
        warehouse_id=wh_id,
        statement=statement,
        wait_timeout="60s",
    )
    if not result.result or not result.result.data_array:
        return []

    columns = [c.name for c in (result.manifest.schema.columns or [])]
    return [dict(zip(columns, row)) for row in result.result.data_array]


def register(mcp) -> None:

    @mcp.tool(
        description=(
            "Get data quality summary for a Silver table: "
            "null rates, duplicate counts, and record age. "
            "Specify the full three-part table name."
        )
    )
    def get_quality_summary(full_table_name: str) -> dict:
        """
        Return quality metrics for a Silver table.

        Args:
            full_table_name: e.g. 'main_prod.silver_sales.orders'
        """
        rows = _sql(f"""
            SELECT
                COUNT(*)                                  AS total_rows,
                SUM(CASE WHEN _processed_at IS NULL
                         THEN 1 ELSE 0 END)              AS missing_processed_at,
                MAX(_processed_at)                        AS latest_record,
                MIN(_processed_at)                        AS earliest_record,
                DATEDIFF(now(), MAX(_processed_at))       AS age_days
            FROM {full_table_name}
        """)
        return {"table": full_table_name, "metrics": rows[0] if rows else {}}

    @mcp.tool(
        description=(
            "List quarantine records for a table. "
            "Use to investigate why records were rejected. "
            "Returns up to 100 records from the quarantine table."
        )
    )
    def list_quarantine_records(
        domain: str,
        feature: str,
        catalog: Optional[str] = None,
        limit: int = 50,
    ) -> list[dict]:
        """
        List records in the quarantine table for a given domain/feature.

        Args:
            domain: Business domain (e.g. 'sales').
            feature: Entity/feature name (e.g. 'orders').
            catalog: Unity Catalog name. Defaults to DBDE_CATALOG env var.
            limit: Max records to return (default 50, max 100).
        """
        cat = catalog or os.getenv("DBDE_CATALOG", "main_dev")
        quarantine_table = f"{cat}.quarantine_{domain}.{feature}_quarantine"
        limit = min(limit, 100)

        return _sql(f"""
            SELECT *
            FROM {quarantine_table}
            ORDER BY _quarantine_at DESC
            LIMIT {limit}
        """)

    @mcp.tool(
        description=(
            "Get null rate per column for a table. "
            "Useful for identifying data quality issues at column level."
        )
    )
    def get_null_rates(full_table_name: str) -> list[dict]:
        """
        Compute null rate for each column in the table.

        Args:
            full_table_name: Three-part table name.
        """
        # First get column list
        client = _client()
        table = client.tables.get(full_name=full_table_name)
        if not table.columns:
            return []

        column_names = [c.name for c in table.columns]
        null_exprs = ", ".join(
            f"ROUND(SUM(CASE WHEN `{c}` IS NULL THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 4) AS `{c}`"
            for c in column_names
        )

        rows = _sql(f"SELECT {null_exprs} FROM {full_table_name}")
        if not rows:
            return []

        return [
            {"column": col, "null_rate_pct": rows[0].get(col)}
            for col in column_names
        ]

    @mcp.tool(
        description=(
            "Get MLflow experiment metrics for pipeline runs of a specific feature. "
            "Returns the last N runs with quality score and row counts."
        )
    )
    def get_pipeline_run_metrics(
        domain: str,
        feature: str,
        limit: int = 10,
    ) -> list[dict]:
        """
        Query MLflow tracking for recent pipeline run metrics.

        Args:
            domain: Business domain (e.g. 'sales').
            feature: Entity name (e.g. 'orders').
            limit: Number of recent runs (default 10).
        """
        experiment_path = f"/dbde-framework/{domain}_{feature}"
        limit = min(limit, 50)

        rows = _sql(f"""
            SELECT
                run_id,
                run_name,
                start_time,
                metrics.quality_score,
                metrics.rows_ingested,
                metrics.rows_quarantined,
                status
            FROM mlflow.default.runs
            WHERE experiment_name = '{experiment_path}'
            ORDER BY start_time DESC
            LIMIT {limit}
        """)
        return rows
