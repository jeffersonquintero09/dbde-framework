# DBDE Framework — Instrucciones para Agentes de IA

Este documento es la fuente de verdad para cualquier agente que trabaje en este repositorio.
Se aplica a: Claude Code, OpenCode, Kilo Code, Gemini CLI, Cursor, VS Code Copilot, Codex, Windsurf, Kimi, Kiro, Qwen, Antigravity, OpenClaw, Genie Code.

---

### CRITICAL: Skill Loading (read this first)

**Before invoking ANY SDD phase or /sdd command, you MUST load these skills:**

1. Load `skills/sdd-workflow/SKILL.md` — the mandatory workflow framework  
2. Load `skills/sdd-reflection/SKILL.md` — the reflection harness

For API-specific syntax, also load the corresponding AI Dev Kit skill:
3. Load `.claude/skills/databricks-spark-declarative-pipelines/SKILL.md` — for DLT/SDP syntax
4. Load `.claude/skills/databricks-bundles/SKILL.md` — for deployment configuration
5. Load `.claude/skills/databricks-unity-catalog/` — for UC operations

See [`skills/SKILL-REGISTRY.md`](skills/SKILL-REGISTRY.md) for the complete cross-reference between DBDE skills (WHAT/WHY) and AI Dev Kit skills (HOW/syntax).

For cross-session persistence with Engram Memory (Gentle AI):
6. Load `docs/engram-memory.md` — for hybrid persistence mode

For Databricks infrastructure operations:
7. Load `docs/mcp-server-workflow.md` — for MCP tools (catalog, jobs, quality, pipelines)

Failure to load the workflow + reflection skills will result in missing critical workflow context and skipped reflection reviews.

---

## Identidad del proyecto

Este es un framework de **Data Engineering para Databricks** que opera bajo los principios de:
- **Spec-Driven Development (SDD)**: ningún código existe sin especificación aprobada
- **Harness Engineering**: runtime reusable con contratos de datos explícitos
- **Medallion Architecture**: Bronze → Silver → Gold como patrón estándar

---

## Reglas absolutas (nunca violar)

1. **NUNCA implementes código sin que exista un spec aprobado** en `openspec/changes/<change-id>/`
2. **NUNCA modifiques el framework runtime** (`framework/src/`) sin actualizar las pruebas correspondientes
3. **NUNCA hagas merge a producción** sin evidencia de pruebas ejecutadas
4. **SIEMPRE mantén trazabilidad**: cada tarea debe apuntar a una sección del spec
5. **SIEMPRE usa Unity Catalog** con formato `catalog.schema.table`
6. **NUNCA hardcodees credenciales, tokens ni secrets** en ningún archivo

---

## Flujo de trabajo SDD obligatorio (con Reflection Harness + Data Contracts)

> **Reflection Harness** — [Reflection SDD (Peng Qian, 2026)](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)

```
[Explore] → [explore-brief] → [Propose] → [Reflect → Fix → ❄️ Freeze]
                                    ↓
                              [Specs] → [Reflect → Fix → ❄️ Freeze]
                                    ↓
                              [Design] → [Reflect → Fix → ❄️ Freeze]
                                    ↓
                           [Contract] → [Reflect → Fix → ❄️ Freeze]  ⬅ NEW
                                    ↓
                              [Tasks] → [Reflect → Fix → ❄️ Freeze]
                                    ↓
               [Implement + run-log] → [Verify] → [Archive]
```

### CRITICAL: Batched Creation + Reflection

**NUNCA crees todos los artefactos de una vez. Crear y revisar en lotes:**

```
1. proposal.md → @sdd-reflector revisa → arreglar issues 🔴 → ❄️ FREEZE proposal
2. specs/*.md  → @sdd-reflector revisa (contra proposal frozen) → arreglar → ❄️ FREEZE specs
3. design.md   → @sdd-reflector revisa (contra proposal + specs frozen) → arreglar → ❄️ FREEZE design
4. contract.md → @sdd-reflector revisa (contra specs + design frozen) → arreglar → ❄️ FREEZE contract
5. tasks.md    → @sdd-reflector revisa (contra todo frozen) → arreglar → DONE
```

### Reglas del Reflection Harness

- **MAX_ROUNDS = 5**: Si un lote no pasa review en 5 rondas → escalar a humano
- **Single-round pass**: Si "🔴 Outstanding" está vacío → freeze inmediato
- **Frozen = inmutable**: No modificar contenido de decisión en artefactos frozen
- **Reflector usa LLM DIFERENTE** al agente principal para revisión efectiva
- **Todo review se loguea** en `openspec/changes/<change-id>/review-log.md`

### Fase 0: Exploración
Si el feature requiere discusión, crear `openspec/changes/<change-id>/explore-brief.md` (media página):
- Alternativas rechazadas y por qué
- Lista COMPLETA de labels/dimensiones/mappings (no usar "e.g.")
- Flujos de datos cross-module (quién llama a quién, qué parámetros)
- Issues pendientes conocidos

### Fase 1: Propuesta
Crear `openspec/changes/<change-id>/proposal.md` con:
- Problema, objetivo, alcance, riesgos, criterios de aceptación
- **Después de crear**: llamar `@sdd-reflector` → arreglar issues 🔴 → FREEZE

### Fase 2: Especificación
Crear `openspec/changes/<change-id>/specs/<feature>.md` con:
- Requerimientos funcionales, escenarios GIVEN/WHEN/THEN, contratos de datos
- **Después de crear**: llamar `@sdd-reflector` (contra proposal frozen) → arreglar 🔴 → FREEZE

### Fase 3: Diseño
Crear `openspec/changes/<change-id>/design.md` con:
- Arquitectura, modelo de datos, estrategia de ejecución, observabilidad
- **Después de crear**: llamar `@sdd-reflector` (contra proposal + specs frozen) → arreglar 🔴 → ❄️ FREEZE

### Fase 4: Contrato de Datos ⬅ NEW
Crear `openspec/changes/<change-id>/contract.md` con:
- Schema completo (columnas, tipos, nullable, PKs), quality rules, PII classification, SLA, lineage
- Template: `docs/data_contracts/template.md`
- **Después de crear**: llamar `@sdd-reflector` (contra specs + design frozen) → arreglar 🔴 → ❄️ FREEZE

### Fase 5: Planificación
Crear `openspec/changes/<change-id>/tasks.md` con:
- Lista de tareas numeradas (< 2h cada una), cada una mapeada a una sección del spec
- **Después de crear**: llamar `@sdd-reflector` (contra todo frozen) → arreglar 🔴 → DONE

### Fase 6: Implementación (+ run-log ⬅ NEW)
- Código en `databricks/notebooks/`, `databricks/jobs/`, `databricks/pipelines/`
- Funciones reusables en `framework/src/` (nunca modificar sin PR)
- Cada notebook debe estar documentado y usar el framework runtime
- **Append a `run-log.md`**: cada ejecución de agente registra agente/modelo, comandos, archivos, decisiones, resultado

### Fase 7: Verificación + Observabilidad ⬅ UPDATED
- Crear `openspec/changes/<change-id>/testing.md`
- Ejecutar pruebas en `framework/tests/`
- Validar calidad de datos con `framework/src/quality.py`
- Verificar métricas en MLflow (observability-by-default)
- Verificar lineage en Unity Catalog

### Fase 8: Promoción por ambientes ⬅ NEW
- Dev (feature/*) → Staging (main) → Production (tags)
- Seguir gates en `docs/runbooks/environment-promotion.md`
- Validar quality score ≥ 0.99 antes de prod

### Fase 9: PR y Archivo
- PR con evidencia de spec, diseño, contract, tareas y pruebas
- Archivar en `openspec/changes/archive/`
- El archive-report del reflector sirve como auditoría

---

## Convenciones de código

### Python / PySpark
```python
# Siempre importar desde el framework runtime
from framework.src.config import FrameworkConfig
from framework.src.pipeline import PipelineOrchestrator
from framework.src.quality import DataQualityRunner
from framework.src.logging import get_logger

# Formato de tablas Unity Catalog
catalog = config.catalog        # e.g., "main"
schema = config.schema          # e.g., "bronze_sales"
table = f"{catalog}.{schema}.orders_raw"
```

### Notebooks Databricks
- Notebook 01_ingest: Bronze layer (raw ingestion)
- Notebook 02_transform: Silver layer (cleaning, conforming)
- Notebook 03_validate: Quality checks
- Notebook 04_publish: Gold layer (aggregations, serving)

### Nomenclatura de tablas
| Capa | Patrón |
|---|---|
| Bronze | `<catalog>.bronze_<domain>.<source>_raw` |
| Silver | `<catalog>.silver_<domain>.<entity>` |
| Gold | `<catalog>.gold_<domain>.<dataset>` |

### Variables de ambiente
```python
# Obtener de Databricks Secrets o env vars - NUNCA hardcodear
import os
token = os.environ.get("DATABRICKS_TOKEN")  # O usar dbutils.secrets.get()
```

---

## Estructura obligatoria de cada feature

```
openspec/changes/<change-id>/
├─ proposal.md      # Por qué y qué
├─ design.md        # Cómo técnicamente
├─ tasks.md         # Lista de trabajo incremental
├─ testing.md       # Criterios de validación
└─ specs/
   └─ <feature>.md  # Especificación formal
```

---

## Comandos SDD (invocar cuando corresponda)

- `/sdd:propose <nombre>` → iniciar propuesta
- `/sdd:spec` → formalizar especificación
- `/sdd:design` → generar diseño técnico
- `/sdd:plan` → desglosar tareas
- `/sdd:implement` → implementar desde spec
- `/sdd:test` → ejecutar verificaciones
- `/sdd:review` → revisión pre-PR
- `/sdd:archive` → archivar cambio completado

---

## Contexto de arquitectura

Leer siempre antes de implementar:
- `openspec/specs/system.md` — spec viva del sistema
- `docs/architecture.md` — arquitectura del framework
- `docs/decisions/` — decisiones de arquitectura registradas

---

## Patrones Databricks requeridos

### DLT (Delta Live Tables)
```python
import dlt
from pyspark.sql.functions import *

@dlt.table(
    name="orders_raw",
    comment="Bronze: raw orders from source system",
    table_properties={"quality": "bronze", "pipelines.autoOptimize.managed": "true"}
)
def orders_raw():
    return spark.readStream.format("cloudFiles") \
        .option("cloudFiles.format", "json") \
        .load(source_path)
```

### Asset Bundles
```yaml
# databricks/jobs/<job-name>.yml
bundle:
  name: dbde-framework
targets:
  dev:
    mode: development
  prod:
    mode: production
```

### Unity Catalog
```sql
-- Siempre con catalog.schema.table
CREATE TABLE IF NOT EXISTS main.bronze_sales.orders_raw (
  order_id STRING,
  ingested_at TIMESTAMP,
  _source_file STRING
) USING DELTA;
```

---

## Reglas de calidad de datos

Todo pipeline debe validar:
1. **Nulos**: columnas clave no deben ser nulas
2. **Duplicados**: clave primaria debe ser única en silver
3. **Tipos**: esquema debe coincidir con el contrato
4. **Cardinalidad**: rangos esperados de valores
5. **Frescura**: datos no deben exceder el SLA de latencia

---

## Observabilidad obligatoria

```python
from framework.src.logging import get_logger
logger = get_logger(__name__)

# Siempre registrar: inicio, fin, métricas, errores
logger.info("pipeline_start", feature="orders", layer="bronze", rows_read=count)
logger.info("pipeline_end", feature="orders", layer="bronze", rows_written=written, duration_s=duration)
```

---

## Seguridad y gobierno

- Unity Catalog: permisos mínimos necesarios
- Secrets: usar Databricks Secrets, nunca variables en claro
- PII: clasificar con tags de Unity Catalog (`pii=true`)
- Lineage: activar Unity Catalog lineage en todos los pipelines

---

## Prohibiciones explícitas

- No usar `display()` en código de producción (solo notebooks de exploración)
- No usar `spark.sql()` para DDL en producción (usar Asset Bundles)
- No acumular lógica de negocio en notebooks (va en `framework/src/`)
- No crear tablas temporales sin `_tmp` suffix y cleanup
- No commitear archivos `.env`, `*.token`, credenciales de ningún tipo
