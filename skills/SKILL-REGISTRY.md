# DBDE → AI Dev Kit Skill Cross-Reference Registry

> **Propósito**: Cada DBDE skill (QUÉ construir) referencia explícitamente su skill equivalente del AI Dev Kit (CÓMO usar la API).  
> **Fuente AI Dev Kit**: [github.com/databricks-solutions/ai-dev-kit](https://github.com/databricks-solutions/ai-dev-kit)  
> **Mantenimiento**: Actualizar cuando el AI Dev Kit agregue o modifique skills.

---

## Capa 1: DBDE Skills (QUÉ + POR QUÉ)

Estos skills enseñan **patrones arquitectónicos y decisiones de diseño** para Data Engineering en Databricks.

| DBDE Skill | Descripción | Cuándo cargarlo |
|---|---|---|
| `skills/data-engineering.md` | Patrones Medallion: Auto Loader, MERGE, SCD2 | Antes de escribir cualquier notebook |
| `skills/data-quality.md` | Quality checks, thresholds, quarantine | Antes de implementar validación |
| `skills/spark-optimization.md` | Shuffle, broadcast, OPTIMIZE, Z-ORDER | Optimización de queries lentas |
| `skills/databricks-patterns.md` | DLT, Asset Bundles, UC, MLflow, Genie | Configuración de plataforma |
| `skills/medallion-architecture.md` | Decisiones de diseño: layers, naming, partitioning | Nuevos dominios o pipelines |
| `skills/data-analysis.md` | Profiling, distribución, anomalías | Exploración y debugging |
| `skills/bi-development.md` | Genie Space, AI/BI dashboards, SQL templates | Consumo de datos |
| `skills/sdd-workflow/SKILL.md` | SDD workflow con reflection harness | Cualquier SDD phase |
| `skills/sdd-reflection/SKILL.md` | Reflection methodology | Review de artefactos |
| `skills/notebook-template.md` | Estructura obligatoria de notebooks | Generar notebooks |

---

## Capa 2: AI Dev Kit Skills (CÓMO — API)

Estos skills enseñan **la sintaxis exacta de la API de Databricks**. Se instalan con `dbde skills install`.

### Data Engineering

| AI Dev Kit Skill | API que enseña | DBDE Skill que lo referencia |
|---|---|---|
| `databricks-spark-declarative-pipelines` | SDP/DLT en SQL y Python (streaming tables, materialized views, CDC, SCD2, Auto Loader) | `data-engineering.md`, `databricks-patterns.md` |
| `databricks-jobs` | Multi-task workflows, triggers, schedules, task types, environments | `databricks-patterns.md` |
| `databricks-synthetic-data-gen` | Generación de datos sintéticos con Spark + Faker | `data-analysis.md` |
| `databricks-iceberg` | Apache Iceberg tables (Managed/Foreign), UniForm | `databricks-patterns.md` |

### Unity Catalog & Storage

| AI Dev Kit Skill | DBDE Skill que lo referencia |
|---|---|
| `databricks-unity-catalog` | `data-engineering.md`, `databricks-patterns.md` |
| `databricks-python-sdk` (ejemplos UC) | `data-engineering.md` |

### Deploy & CI/CD

| AI Dev Kit Skill | DBDE Skill que lo referencia |
|---|---|
| `databricks-bundles` | `databricks-patterns.md` |
| `databricks-apps-python` | `databricks-patterns.md` |

### AI/ML

| AI Dev Kit Skill | DBDE Skill que lo referencia |
|---|---|
| `databricks-agent-bricks` | `databricks-patterns.md` |
| `databricks-genie` | `bi-development.md` |
| `databricks-model-serving` | `databricks-patterns.md` |
| `databricks-mlflow-evaluation` | `data-quality.md` |
| `databricks-ai-functions` | `data-analysis.md` |

---

## Regla de carga en agentes

Cuando un agente necesita implementar algo, DEBE cargar **dos skills en orden**:

```
1. DBDE skill  →  "¿QUÉ patrón uso y POR QUÉ?"
2. AI Dev Kit skill → "¿CÓMO escribo la sintaxis exacta de la API?"
```

**Ejemplo**: Un agente que necesita crear un DLT pipeline:

```
1. Carga skills/medallion-architecture.md   → "¿Cuándo usar DLT vs Jobs? ¿Cómo nombrar las tablas?"
2. Carga databricks-spark-declarative-pipelines → "¿Sintaxis de @dlt.table? ¿STREAM read_files()?"
```

Sin el paso 1, el agente usa la API correctamente pero con decisiones arquitectónicas incorrectas.
Sin el paso 2, el agente sabe qué hacer pero no la sintaxis.

---

## Mapeo detallado por DBDE skill

### data-engineering.md

```
See .claude/skills/databricks-spark-declarative-pipelines/SKILL.md for SDP/DLT API details:
- @dlt.table decorator syntax
- STREAM read_files() for Auto Loader ingestion
- APPLY CHANGES INTO for CDC/SCD2
- CREATE MATERIALIZED VIEW for Gold aggregations

See .claude/skills/databricks-unity-catalog/ for:
- CREATE TABLE with 3-level names
- Column masking for PII
- External locations for cloud storage

See .claude/skills/databricks-python-sdk/examples/4-unity-catalog.py for:
- Catalogs, schemas, tables CRUD via SDK
- Volumes for file staging
```

### data-quality.md

```
See .claude/skills/databricks-spark-declarative-pipelines/SKILL.md for:
- @dlt.expect_or_drop() for streaming quality checks
- @dlt.expect_or_fail() for blocking quality checks

See .claude/skills/databricks-mlflow-evaluation/SKILL.md for:
- mlflow.evaluate() for quality scoring
- Custom metrics and thresholds
```

### databricks-patterns.md

```
See .claude/skills/databricks-bundles/SKILL.md for:
- databricks.yml structure
- Multi-target deployment (dev/stg/prod)
- Variable substitution with ${var.name}

See .claude/skills/databricks-jobs/examples.md for:
- Multi-task job YAML
- Task dependencies and retry policies

See .claude/skills/databricks-agent-bricks/SKILL.md for:
- manage_mas() for Supervisor Agents
- genie_space_id, endpoint_name configuration
```

### bi-development.md

```
See .claude/skills/databricks-genie/SKILL.md for:
- Creating Genie Spaces
- Conversation API
- Table comments for natural language context

See .claude/skills/databricks-apps-python/SKILL.md for:
- AppKit scaffolding for custom BI apps
- Analytics plugin for SQL queries
```

---

## Instalación

```bash
# Instalar todo (AI Dev Kit + DBDE skills)
dbde skills install

# Solo AI Dev Kit para Claude Code
dbde skills install --source databricks --agent claude-code

# Solo DBDE skills para Cursor
dbde skills install --source dbde --agent cursor

# Actualizar skills desactualizados
dbde skills update
```

---

## Referencias

- [AI Dev Kit README (skills list)](https://github.com/databricks-solutions/ai-dev-kit/tree/main/databricks-skills)
- [DBDE Skills Directory](../skills/)
- [DBDE Implementation Guide](../docs/IMPLEMENTATION-GUIDE.md)
