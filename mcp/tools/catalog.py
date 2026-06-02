"""
MCP Tools — Unity Catalog operations
Provides AI agents with read access to catalog/schema/table metadata.
"""

import os
from typing import Optional
from databricks.sdk import WorkspaceClient


def _client() -> WorkspaceClient:
    """Return an authenticated Databricks SDK client using environment variables."""
    return WorkspaceClient(
        host=os.environ["DATABRICKS_HOST"],
        token=os.environ["DATABRICKS_TOKEN"],
    )


def register(mcp) -> None:
    """Register all catalog tools onto the MCP server instance."""

    @mcp.tool(
        description=(
            "List all catalogs in the Unity Catalog metastore. "
            "Returns catalog names and their comments."
        )
    )
    def list_catalogs() -> list[dict]:
        """List available Unity Catalog catalogs."""
        client = _client()
        return [
            {"name": c.name, "comment": c.comment, "owner": c.owner}
            for c in client.catalogs.list()
        ]

    @mcp.tool(
        description=(
            "List schemas (databases) inside a Unity Catalog catalog. "
            "Use this before listing tables to understand the schema structure."
        )
    )
    def list_schemas(catalog_name: str) -> list[dict]:
        """
        List all schemas in the given catalog.

        Args:
            catalog_name: Unity Catalog catalog name (e.g. 'main_prod').
        """
        client = _client()
        return [
            {"name": s.name, "full_name": s.full_name, "comment": s.comment}
            for s in client.schemas.list(catalog_name=catalog_name)
        ]

    @mcp.tool(
        description=(
            "List tables in a Unity Catalog schema. "
            "Returns table names, types (MANAGED/EXTERNAL), and comments."
        )
    )
    def list_tables(catalog_name: str, schema_name: str) -> list[dict]:
        """
        List all tables in the given schema.

        Args:
            catalog_name: Unity Catalog catalog name.
            schema_name: Schema name (e.g. 'silver_sales').
        """
        client = _client()
        return [
            {
                "name": t.name,
                "full_name": t.full_name,
                "table_type": str(t.table_type),
                "comment": t.comment,
                "owner": t.owner,
            }
            for t in client.tables.list(catalog_name=catalog_name, schema_name=schema_name)
        ]

    @mcp.tool(
        description=(
            "Get the schema (columns and data types) of a specific table. "
            "Use the three-part name: catalog.schema.table."
        )
    )
    def get_table_schema(full_table_name: str) -> dict:
        """
        Return column definitions for the given table.

        Args:
            full_table_name: Three-part table name (e.g. 'main_prod.silver_sales.orders').
        """
        parts = full_table_name.split(".")
        if len(parts) != 3:
            return {"error": "full_table_name must be catalog.schema.table"}

        client = _client()
        catalog_name, schema_name, table_name = parts
        table = client.tables.get(full_name=full_table_name)

        columns = []
        if table.columns:
            columns = [
                {
                    "name": c.name,
                    "type": str(c.type_name),
                    "nullable": c.nullable,
                    "comment": c.comment,
                }
                for c in table.columns
            ]

        return {
            "full_name": table.full_name,
            "comment": table.comment,
            "owner": table.owner,
            "table_type": str(table.table_type),
            "columns": columns,
        }

    @mcp.tool(
        description=(
            "Get row count and basic statistics for a table using SQL. "
            "Requires SELECT permission on the table."
        )
    )
    def get_table_stats(full_table_name: str) -> dict:
        """
        Return row count and recent update time for the table.

        Args:
            full_table_name: Three-part table name (e.g. 'main_prod.gold_sales.daily_revenue').
        """
        client = _client()

        result = client.statement_execution.execute_statement(
            warehouse_id=os.environ["DATABRICKS_SQL_WAREHOUSE_ID"],
            statement=f"SELECT COUNT(*) AS row_count FROM {full_table_name}",
            wait_timeout="30s",
        )

        row_count = None
        if result.result and result.result.data_array:
            row_count = int(result.result.data_array[0][0])

        return {
            "table": full_table_name,
            "row_count": row_count,
        }
