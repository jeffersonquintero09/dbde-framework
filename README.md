# DBDE Framework — Data Engineering Framework para Databricks con Agentes de IA

> Framework portable de Data Engineering basado en **Spec-Driven Development** y **Harness Engineering**, diseñado para trabajar con cualquier agente de IA sobre Databricks.

---

## ¿Qué es DBDE Framework?

DBDE (Databricks Data Engineering Framework) combina **5 pilares fundamentales**:

| Pilar | Qué aporta |
|---|---|
| **Spec-Driven Development (SDD)** | Ningún código existe sin especificación aprobada |
| **Reflection Harness** | Revisión cross-model de artefactos SDD antes de implementar — eleva calidad al nivel de modelos premium |
| **Data Contracts** | Schema, calidad, PII y SLA como artefacto independiente y versionado |
| **Harness Engineering** | Runtime reusable separado del feature code — versionable como Python wheel |
| **Databricks Native** | Delta Lake, Unity Catalog, DLT, Asset Bundles, MLflow, Genie Space |

El framework es **agnóstico al agente**: funciona con Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Kiro, Kimi, VS Code Copilot, Windsurf, Qwen Code, y más.

---

## Agentes soportados

| Agente | Modo | Configuración | Reflector |
|---|---|---|---|
| Claude Code | Full (Task tool) | `CLAUDE.md` + `.claude/skills/` | `.claude/agents/sdd-reflector.md` |
| OpenCode | Full (multi-mode) | `opencode.json` + `.opencode/` | `opencode.json` [models.reflector] |
| Kilo Code | Full (multi-mode) | `opencode.json` (compatible) | `opencode.json` [models.reflector] |
| Gemini CLI | Full (experimental) | `.gemini/GEMINI.md` + `.gemini/agents/` | `.gemini/agents/sdd-reflector.md` |
| Cursor | Full (native subagents) | `.cursor/rules` + `.cursor/agents/` | `.cursor/agents/sdd-reflector.md` |
| VS Code Copilot | Full (runSubagent) | `.github/copilot-instructions.md` | Copilot instructions |
| Codex | Solo-agent | `.codex/config.toml` | `.codex/agents/sdd-reflector.md` |
| Windsurf | Solo-agent | `.windsurf/workflows/` | Workflow step |
| Kimi Code | Full (custom agents) | `.kimi/agents/` | `.kimi/agents/sdd-reflector.md` |
| Kiro IDE | Full (native subagents) | `.kiro/agents/` | `.kiro/agents/sdd-reflector.md` |
| Qwen Code | Full (sub-agents) | `.qwen/commands/` | `.qwen/agents/` |
| Antigravity | Solo-agent + Mission Control | `AGENTS.md` | AGENTS.md workflow |
| OpenClaw | Solo-agent | `AGENTS.md` | AGENTS.md workflow |
| Genie Code | MCP + local files | `mcp/server.py` + `.claude/skills/` | MCP tool |

---

## Estructura del repositorio

```
dbde-framework/
├─ AGENTS.md                    # Instrucciones universales para todos los agentes
├─ CLAUDE.md                    # Instrucciones específicas para Claude Code
├─ opencode.json                # Configuración OpenCode / Kilo Code
├─ openspec/
│  ├─ changes/                  # Features en desarrollo (una carpeta por cambio)
│  └─ specs/
│     └─ system.md              # Spec viva del sistema completo
├─ framework/
│  ├─ src/
│  │  ├─ config.py              # Configuración centralizada por ambiente
│  │  ├─ pipeline.py            # Orquestador de pipelines medallion
│  │  ├─ quality.py             # Motor de validación de datos
│  │  ├─ logging.py             # Observabilidad y trazabilidad
│  │  └─ contracts.py           # Contratos de datos y esquemas
│  └─ tests/                    # Pruebas del runtime
├─ databricks/
│  ├─ notebooks/                # Notebooks documentados y testeados
│  ├─ jobs/                     # Definiciones de Databricks Jobs
│  ├─ pipelines/                # DLT Pipelines
│  ├─ sql/                      # SQL para Unity Catalog
│  ├─ dashboards/               # AI/BI Dashboards
│  └─ serving/                  # Model Serving endpoints
├─ mcp/
│  ├─ server.py                 # Servidor MCP para Genie Code y otros clientes
│  └─ tools/                    # Herramientas expuestas via MCP
├─ skills/                      # Skills de Data Engineering para agentes
│  ├─ sdd-workflow/SKILL.md     # SDD workflow con Reflection Harness
│  ├─ sdd-reflection/SKILL.md   # Metodología del Reflection Harness
│  ├─ data-engineering.md       # Patrones Medallion y Auto Loader
│  ├─ data-quality.md           # Data quality checks y thresholds
│  ├─ spark-optimization.md     # Performance patterns
│  ├─ databricks-patterns.md    # Plataforma Databricks
│  ├─ medallion-architecture.md # Decisiones de diseño
│  ├─ data-analysis.md          # Análisis de datos
│  └─ bi-development.md         # Genie Space y dashboards
├─ docs/
│  ├─ architecture.md
│  ├─ IMPLEMENTATION-GUIDE.md   # Guía completa paso a paso
│  ├─ decisions/                # Architecture Decision Records
│  ├─ runbooks/                 # Runbooks operativos
│  └─ data_contracts/           # Contratos de datos versionados
├─ .claude/
│  ├─ skills/                   # Skills para Claude Code / Genie Code
│  └─ agents/
│     ├─ sdd-proposer.md        # Sub-agente: propuesta
│     ├─ sdd-designer.md        # Sub-agente: diseño
│     ├─ sdd-implementer.md     # Sub-agente: implementación
│     ├─ sdd-reviewer.md        # Sub-agente: verificación
│     ├─ sdd-tester.md          # Sub-agente: pruebas
│     └─ sdd-reflector.md       # 🔍 Reflection agent (read-only, LLM diferente)
├─ .cursor/
│  ├─ rules                     # Reglas de Cursor
│  └─ agents/                   # Sub-agentes SDD para Cursor
│     ├─ sdd-proposer.md
│     ├─ sdd-designer.md
│     ├─ sdd-implementer.md
│     ├─ sdd-reviewer.md
│     ├─ sdd-tester.md
│     └─ sdd-reflector.md       # 🔍 Reflection agent (read-only)
├─ .codex/                      # Configuración Codex
├─ .gemini/
│  ├─ GEMINI.md                 # Instrucciones Gemini CLI
│  └─ agents/
│     ├─ sdd-orchestrator.md
│     └─ sdd-reflector.md       # 🔍 Reflection agent (Gemini 2.5 Flash)
├─ .windsurf/workflows/         # Workflows para Windsurf
├─ .kimi/agents/
│  ├─ sdd-orchestrator.md       # Orquestador SDD
│  └─ sdd-reflector.md          # 🔍 Reflection agent (read-only)
├─ .kiro/
│  ├─ steering/                 # Steering context
│  └─ agents/
│     ├─ sdd-orchestrator.md
│     └─ sdd-reflector.md       # 🔍 Reflection agent (read-only)
├─ .qwen/commands/              # Comandos para Qwen Code
└─ .github/
   ├─ copilot-instructions.md   # Instrucciones para VS Code Copilot
   └─ workflows/                # CI/CD GitHub Actions
```

---

## Ciclo de trabajo (SDD con Reflection Harness + Data Contracts)

```
Explore → explore-brief → Propose → 🔍 Reflect → Specs → 🔍 Reflect → Design → 🔍 Reflect → Contract → 🔍 Reflect → Tasks → 🔍 Reflect → Implement + run-log → Verify → Archive
                        (LLM dif)          (LLM dif)        (LLM dif)        (LLM dif)        (LLM dif)                   (LLM dif)          (audit trail)
```

> **Reflection Harness**: Un agente revisor (`@sdd-reflector`) que corre en un LLM diferente revisa cada artefacto antes de congelarlo.
> **Data Contracts**: Schema, calidad, PII y SLA como artefacto independiente entre design y tasks.
> **Run Log**: Cada ejecución de agente registra evidencia (modelo, comandos, decisiones, resultado).

### Comandos principales (slash commands)

| Comando | Propósito |
|---|---|
| `/sdd:propose <feature>` | Crear propuesta de cambio |
| `/sdd:spec` | Formalizar la especificación |
| `/sdd:design` | Generar diseño técnico |
| `/sdd:plan` | Desglosar en tareas |
| `/sdd:reflect` | Activar reflection harness manualmente (`@sdd-reflector`) |
| `/sdd:implement` | Implementar desde spec |
| `/sdd:test` | Ejecutar verificaciones |
| `/sdd:review` | Revisión pre-PR |
| `/sdd:archive` | Archivar el cambio |

---

## 🛠 CLI — `dbde` (Herramienta de línea de comandos)

El framework incluye una CLI para gestionar el ciclo de vida completo del proyecto. **Instalación en un comando:**

```bash
cd cli && pip install -e .
dbde --help
```

### Comandos principales

| Comando | Propósito |
|---|---|
| `dbde init` | Wizard interactivo de configuración (workspace, UC, agentes, skills, reflection) |
| `dbde skills install` | Instala skills AI Dev Kit + DBDE para todos los agentes detectados |
| `dbde skills list` | Lista skills disponibles por fuente y agente |
| `dbde doctor` | Valida el setup completo (config, skills, agentes, OpenSpec, bundle) |
| `dbde sdd propose <name>` | Crea una propuesta SDD sin necesitar slash command |
| `dbde sdd status` | Estado de los changes activos |
| `dbde deploy dev` | Deploy a dev (`databricks bundle deploy -t dev`) |
| `dbde deploy staging` | Deploy a staging |
| `dbde deploy prod` | Deploy a prod (requiere confirmación) |

### `.dbde.yaml` — Configuración central del proyecto

Generado por `dbde init`, versionado en git. Define:

- Databricks workspace + Unity Catalog por ambiente
- Agentes detectados y configurados
- Versiones de skills (AI Dev Kit + DBDE)
- Reflection Harness (modelo, max rounds)
- Quality gates (bronze/silver/gold thresholds)
- Estrategia de deployment (dev/stg/prod)

---

## Inicio rápido

### 1. Prerequisitos

- Python 3.11+
- Databricks CLI autenticado (`databricks configure`)
- uv (gestor de paquetes Python)
- Un agente de IA (Claude Code, Cursor, OpenCode, etc.)

### 2. Instalar dependencias del framework

```bash
uv pip install -r framework/requirements.txt
```

### 3. Configurar el agente

Abre el agente de tu preferencia en este directorio. El agente leerá automáticamente:
- `AGENTS.md` o `CLAUDE.md` según el agente
- Los skills en `.claude/skills/` o el directorio equivalente
- La spec del sistema en `openspec/specs/system.md`

### 4. Iniciar un feature

Indica al agente: `/sdd:propose "ingesta de datos desde S3 a bronze layer"`

---

## Documentacion completa

| Documento | Contenido |
|---|---|
| **[docs/IMPLEMENTATION-GUIDE.md](docs/IMPLEMENTATION-GUIDE.md)** | Guia paso a paso: proyecto nuevo, existente, data lakes, jobs, SDD |
| **[docs/architecture.md](docs/architecture.md)** | Arquitectura 9-capas, diagramas Mermaid, decisiones de diseno (ADRs) |
| **[docs/engram-memory.md](docs/engram-memory.md)** | Integracion con Engram Memory (Gentle AI) -- persistencia cross-session |
| **[docs/mcp-server-workflow.md](docs/mcp-server-workflow.md)** | MCP Server: herramientas y flujo de trabajo para agentes |
| **[docs/observability.md](docs/observability.md)** | Observabilidad integrada: MLflow, UC lineage, quality monitors, alertas |
| **[docs/runbooks/](docs/runbooks/)** | Runbooks: pipeline failure, data quality, promotion, traceability, system spec |

### Armonia DBDE <-> AI Dev Kit

El DBDE Framework **no reemplaza el AI Dev Kit -- lo orquesta**. Dos capas complementarias:

```
DBDE Skills (QUE + POR QUE)   ->  AI Dev Kit Skills (COMO - API)
skills/medallion-architecture  ->  databricks-spark-declarative-pipelines
skills/data-quality.md         ->  databricks-mlflow-evaluation
skills/databricks-patterns.md  ->  databricks-bundles + databricks-jobs
skills/bi-development.md       ->  databricks-genie
```

Registry completo en: [`skills/SKILL-REGISTRY.md`](skills/SKILL-REGISTRY.md)

### Armonia DBDE <-> Engram Memory (Gentle AI)

El modo `hybrid` en `.dbde.yaml` persiste artefactos SDD en **filesystem + Engram memory** simultaneamente. Ver [`docs/engram-memory.md`](docs/engram-memory.md).

---

## Principios del framework

1. **Spec-first**: ningún código existe sin especificación aprobada
2. **Reflection-before-implementation**: cada artefacto SDD es revisado por `@sdd-reflector` (LLM diferente) antes de congelarse
3. **Contract-first data**: schema, calidad y SLA declarados como artefacto versionado antes de cualquier DDL
4. **Framework separated**: el runtime reusable nunca importa desde feature code
5. **Trazabilidad completa**: spec → diseño → contract → tareas → código → run-log → pruebas → PR
6. **Medallion nativa**: Bronze → Silver → Gold como patrón por defecto
7. **Observability-by-default**: MLflow, lineage y métricas en cada pipeline run
8. **Agnóstico al agente**: funciona con cualquier IDE o herramienta de IA
9. **Governed delivery**: promoción controlada dev → staging → producción con gates explícitos

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Plataforma | Databricks (Unity Catalog, Delta Lake, DLT) |
| Orquestación | Databricks Jobs + Asset Bundles |
| Calidad | Great Expectations / Databricks Data Quality |
| Observabilidad | MLflow + Unity Catalog Lineage |
| CI/CD | GitHub Actions + Databricks Asset Bundles |
| MCP | Python FastMCP / databricks-tools-core |
| Testing | pytest + pyspark testing utilities |

---

## Referencias

| Fuente | Enlace |
|---|---|
| **Databricks AI Dev Kit** | [github.com/databricks-solutions/ai-dev-kit](https://github.com/databricks-solutions/ai-dev-kit) — MCP tools, SDP skills, UC storage, Agent Bricks |
| **Gentleman AI (gentle-ai)** | [github.com/Gentleman-Programming/gentle-ai](https://github.com/Gentleman-Programming/gentle-ai) — SDD 10-fase, Engram memory, multi-agent orchestration |
| **Reflection SDD** | [dataleadsfuture.com](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/) — Peng Qian (2026) — Reflection Harness, batched freeze, cross-model review |
| **OpenSpec Reflection Harness (código)** | [github.com/qtalen/agentic-ai-playground](https://github.com/qtalen/agentic-ai-playground/tree/v0.15.1/15_OpenSpec_Reflection_Harness) — Código fuente del artículo |
| **Guía de implementación** | [docs/IMPLEMENTATION-GUIDE.md](docs/IMPLEMENTATION-GUIDE.md) — Paso a paso completo |

---

## Licencia

MIT — Framework desarrollado para uso en proyectos de Data Engineering con Databricks.
