# MCP Server Workflow — DBDE Framework

> **Server**: `mcp/server.py` (FastMCP 0.4+)  
> **Tools**: `mcp/tools/` — catalog, jobs, quality, pipelines  
> **Protocol**: MCP stdio transport — compatible con Claude Code, Cursor, OpenCode, Genie Code, y otros clientes MCP

---

## ¿Cuándo y cómo usar el MCP Server?

El MCP server expone las operaciones de Databricks como herramientas que los agentes pueden invocar directamente. **No reemplaza los notebooks ni el framework runtime** — es una capa de acceso programático para operaciones de infraestructura y monitoreo.

### Cuándo usar MCP tools

| Escenario | Tool MCP | Alternativa (notebook/CLI) |
|---|---|---|
| Listar catálogos/schemas/tablas | `mcp/tools/catalog.py` | `databricks catalogs list` (CLI) |
| Verificar estado de un job | `mcp/tools/jobs.py` | Databricks Jobs UI |
| Disparar un job manualmente | `mcp/tools/jobs.py` → `trigger_job` | `databricks jobs run-now` (CLI) |
| Consultar métricas de calidad | `mcp/tools/quality.py` | MLflow UI |
| Ver estado de un DLT pipeline | `mcp/tools/pipelines.py` | DLT UI |
| Ejecutar SQL en UC | `mcp/tools/catalog.py` → `execute_sql` | SQL Warehouse UI |

### Cuándo NO usar MCP tools

| Escenario | Usar en su lugar |
|---|---|
| Implementar lógica de pipeline | `databricks/notebooks/` + `framework/src/` |
| Deploy de infraestructura | `databricks bundle deploy` (CLI/CI) |
| Desarrollo de features | SDD workflow (slash commands) |
| Data quality checks en runtime | `framework/src/quality.py` dentro de `pipeline_run()` |

---

## Flujo de trabajo integrado

```mermaid
flowchart TD
    AGENT[AI Agent] -->|SDD Planning| OPENSPEC[openspec/ artifacts]
    AGENT -->|Implementation| NOTEBOOKS[databricks/notebooks/]
    AGENT -->|Infra queries| MCP[MCP Server]
    
    MCP -->|list/get| UC[Unity Catalog]
    MCP -->|trigger/status| JOBS[Databricks Jobs]
    MCP -->|quality metrics| MLFLOW[MLflow]
    MCP -->|pipeline status| DLT[DLT Pipelines]
    
    NOTEBOOKS -->|runtime| FRAMEWORK[framework/src/]
    NOTEBOOKS -->|deploy| BUNDLE[Asset Bundles]
    
    style MCP fill:#c8a000,color:#000
    style OPENSPEC fill:#49a,color:#fff
    style FRAMEWORK fill:#4a9,color:#fff
```

---

## Configuración del MCP Server

### Requisitos

```bash
pip install fastmcp>=0.4 databricks-sdk
```

### Variables de entorno

```bash
export DATABRICKS_HOST=https://adb-xxxx.azuredatabricks.net
export DATABRICKS_TOKEN=dapi...  # O configurar ~/.databrickscfg profile
export DATABRICKS_SQL_WAREHOUSE_ID=abc123  # Para herramientas de quality
```

### Registrar en Claude Code

```json
// claude_desktop_config.json
{
  "mcpServers": {
    "dbde-databricks": {
      "command": "python",
      "args": ["mcp/server.py"],
      "env": {
        "DATABRICKS_HOST": "https://adb-xxxx.azuredatabricks.net",
        "DATABRICKS_TOKEN": "dapi...",
        "DATABRICKS_SQL_WAREHOUSE_ID": "abc123"
      }
    }
  }
}
```

### Registrar en Cursor

```json
// .cursor/mcp.json
{
  "mcpServers": {
    "dbde-databricks": {
      "command": "python",
      "args": ["mcp/server.py"],
      "cwd": "${workspaceFolder}"
    }
  }
}
```

---

## Tools disponibles

### Catalog (`mcp/tools/catalog.py`)

| Tool | Parámetros | Descripción |
|---|---|---|
| `list_catalogs` | — | Lista todos los catálogos en UC |
| `list_schemas` | `catalog_name` | Lista schemas en un catálogo |
| `list_tables` | `catalog_name`, `schema_name` | Lista tablas en un schema |
| `get_table_schema` | `full_table_name` | Devuelve schema de una tabla |
| `get_table_stats` | `full_table_name` | Estadísticas de una tabla |

### Jobs (`mcp/tools/jobs.py`)

| Tool | Parámetros | Descripción |
|---|---|---|
| `list_job_runs` | `job_name`, `limit` | Lista ejecuciones recientes |
| `get_run_status` | `run_id` | Estado detallado de una ejecución |
| `trigger_job` | `job_id`, `parameters` | Dispara un job manualmente |
| `get_task_error` | `run_id`, `task_key` | Error de una tarea específica |

### Quality (`mcp/tools/quality.py`)

| Tool | Parámetros | Descripción |
|---|---|---|
| `get_quality_summary` | `table_name` | Resumen de calidad (score, null rates) |
| `list_quarantine_records` | `table_name`, `limit` | Registros en cuarentena |
| `get_null_rates` | `table_name`, `column` | Tasa de nulos por columna |
| `get_pipeline_run_metrics` | `experiment_path` | Métricas de MLflow |

### Pipelines (`mcp/tools/pipelines.py`)

| Tool | Parámetros | Descripción |
|---|---|---|
| `list_pipelines` | — | Lista DLT pipelines |
| `get_pipeline_status` | `pipeline_id` | Estado de un pipeline |
| `start_pipeline_update` | `pipeline_id` | Inicia actualización |
| `get_pipeline_events` | `pipeline_id`, `limit` | Eventos recientes |

---

## Ejemplos de uso por un agente

### Verificar estado post-deploy

```
Agente: "After deploy to staging, verify the pipeline is healthy."

1. MCP: trigger_job("orders_pipeline_job", {"env": "stg"})
2. MCP: get_run_status(run_id) → RUNNING → SUCCEEDED
3. MCP: get_quality_summary("main_stg.silver_sales.orders") → score: 0.995
4. MCP: get_null_rates("main_stg.silver_sales.orders", "customer_id") → 0.1%
✅ Pipeline healthy.
```

### Debuggear un pipeline fallido

```
Agente: "The orders pipeline failed. Diagnose."

1. MCP: list_job_runs("orders-pipeline-prod", limit=5)
2. MCP: get_task_error(run_id, task_key="transform_silver") 
   → "MERGE failed: PK violation on order_id"
3. MCP: list_quarantine_records("main_prod.quarantine_sales.orders", 20)
   → 15 records with null order_id from source file orders_20260602_1430.json
4. Diagnóstico: source system sent malformed file. Quarantine working correctly.
```

---

## Genie Code — caso especial

Genie Code es un agente de Databricks que se ejecuta dentro del workspace. Usa el MCP server para:

1. **Leer metadata de UC**: `list_tables`, `get_table_schema` para entender datos disponibles
2. **Monitorear calidad**: `get_quality_summary` para verificar health de datos
3. **Disparar jobs**: `trigger_job` para re-ejecutar pipelines fallidos

Configuración: `mcp/server.py` se sirve como `stdio` transport. Genie Code lo consume a través del perfil de Databricks CLI.

---

## Referencias

- [MCP Protocol Spec](https://modelcontextprotocol.io/)
- [FastMCP Documentation](https://github.com/jlowin/fastmcp)
- [Databricks SDK Python](https://github.com/databricks/databricks-sdk-py)
- [DBDE Framework Architecture](architecture.md)
