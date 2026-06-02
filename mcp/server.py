"""
DBDE Framework — MCP Server
Exposes Databricks operations as Model Context Protocol (MCP) tools
for use by AI agents (Claude Code, Gemini CLI, Cursor, etc.)

Usage:
    python mcp/server.py

Environment variables:
    DATABRICKS_HOST       Workspace URL (e.g. https://adb-xxx.azuredatabricks.net)
    DATABRICKS_TOKEN      Personal access token or SP OAuth token
    DBDE_CATALOG          Default catalog (e.g. main_prod)
    DBDE_ENV              Environment: dev | stg | prod
"""

import os
import logging
from fastmcp import FastMCP

from mcp.tools import catalog, jobs, quality, pipelines

log = logging.getLogger(__name__)

# ─── Server configuration ─────────────────────────────────────────────────────
mcp = FastMCP(
    name="dbde-framework",
    version="1.0.0",
    description=(
        "DBDE Framework MCP Server — Databricks Data Engineering tools for AI agents. "
        "Provides: Unity Catalog operations, DLT pipeline management, "
        "job execution, and data quality monitoring."
    ),
    instructions=(
        "Use these tools to interact with the Databricks workspace. "
        "Always specify the catalog explicitly (e.g. main_prod.silver_sales.orders). "
        "Prefer read operations before any write operation. "
        "Never delete or drop tables without explicit user confirmation. "
        "Credentials are loaded from environment variables — never pass tokens as arguments."
    ),
)

# ─── Register tool modules ─────────────────────────────────────────────────────
catalog.register(mcp)
jobs.register(mcp)
quality.register(mcp)
pipelines.register(mcp)


# ─── Server entrypoint ────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    host = os.getenv("MCP_HOST", "127.0.0.1")
    port = int(os.getenv("MCP_PORT", "8000"))

    log.info("Starting DBDE MCP server", extra={"host": host, "port": port})
    mcp.run(transport="stdio")   # stdio for agent integration; use "sse" for HTTP
