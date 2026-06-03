# DBDE Framework — Architecture

> **Versión**: 2.3.0 | **Fecha**: 2026-06-02 | **Estado**: Active

---

## 1. Architecture Layers (9-layer stack)

```
┌──────────────────────────────────────────────────────────────────┐
│                    AGENT LAYER (15 agents)                        │
│  Claude Code · Cursor · OpenCode · Gemini · Codex · Windsurf     │
│  Kimi · Kiro · Qwen · VS Code Copilot · Antigravity · Genie      │
├──────────────────────────────────────────────────────────────────┤
│              SDD LAYER (Spec-Driven Development)                  │
│  ┌────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐          │
│  │Explore │→ │ Propose  │→ │⬤ Reflect│→ │❄️ Freeze │          │
│  │discuss │  │ plan     │  │ audit    │  │ lock     │          │
│  └────────┘  └──────────┘  └──────────┘  └──────────┘          │
│       ↓            ↓              ↓               ↓               │
│  explore-brief  proposal.md   review-log   design.md             │
│                                run-log     specs/*.md             │
│                                            contract.md            │
│                                            tasks.md               │
├──────────────────────────────────────────────────────────────────┤
│           DATA CONTRACTS LAYER (Schema + Quality + SLA)          │
│  ┌─────────────────┐  ┌──────────────────┐  ┌──────────────┐    │
│  │ Schema Contract │  │ Quality Contract │  │ SLA Contract │    │
│  │ columns + types │  │ checks + actions │  │ freshness    │    │
│  │ + PII + PKs     │  │ + thresholds     │  │ + lineage    │    │
│  └─────────────────┘  └──────────────────┘  └──────────────┘    │
│  docs/data_contracts/<entity>-<layer>.md  (versioned, immutable) │
├──────────────────────────────────────────────────────────────────┤
│              HARNESS LAYER (Framework Runtime)                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────┐ │
│  │config.py │ │pipeline  │ │quality   │ │logging   │ │contr- │ │
│  │(envs)    │ │.py (DLT) │ │.py (DQ)  │ │.py (MLf) │ │acts.py│ │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └───────┘ │
│  STRICTLY SEPARATED from feature code — versioned as Python wheel│
├──────────────────────────────────────────────────────────────────┤
│                MEDALLION LAYER (Data)                             │
│  ┌───────────────┐   ┌───────────────┐   ┌───────────────┐      │
│  │ Bronze (raw)  │ → │ Silver (clean)│ → │ Gold (agg)    │      │
│  │ append-only   │   │ MERGE on PK   │   │ overwrite     │      │
│  │ Auto Loader   │   │ DLT expect_*  │   │ Genie Space   │      │
│  └───────────────┘   └───────────────┘   └───────────────┘      │
├──────────────────────────────────────────────────────────────────┤
│          ORCHESTRATION LAYER (Deploy + Promote)                   │
│  ┌─────────────────┐  ┌──────────────────┐  ┌──────────────┐    │
│  │ DEV (feature/*) │→ │ STG (main)       │→ │ PROD (tags)  │    │
│  │ manual trigger  │  │ scheduled 06:00  │  │ scheduled    │    │
│  │ i3.xlarge       │  │ i3.2xlarge       │  │ i3.4xlarge   │    │
│  └─────────────────┘  └──────────────────┘  └──────────────┘    │
│  Databricks Jobs · DLT Pipelines · Asset Bundles · GitHub CI/CD  │
├──────────────────────────────────────────────────────────────────┤
│       AGENT TRACEABILITY LAYER (Run Log + Audit)                  │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ run-log.md per change: agent, model, commands, decisions │    │
│  │ Append-only audit trail — who did what, when, result     │    │
│  └──────────────────────────────────────────────────────────┘    │
├──────────────────────────────────────────────────────────────────┤
│         OBSERVABILITY LAYER (Built-in, not bolt-on)               │
│  ┌───────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────┐ │
│  │ MLflow    │ │ UC       │ │ Quality  │ │ SQL      │ │PD/   │ │
│  │ Metrics   │ │ Lineage  │ │ Monitors │ │ Alerts   │ │Slack │ │
│  └───────────┘ └──────────┘ └──────────┘ └──────────┘ └──────┘ │
│  Standard metrics: records_processed · quality_score · freshness │
└──────────────────────────────────────────────────────────────────┘
```

---

## 2. Layer Descriptions

### 2.1 Agent Layer
15 AI coding agents, each with SDD phase sub-agents + `@sdd-reflector` for cross-model artifact review.

### 2.2 SDD Layer
Spec-Driven Development with Reflection Harness. Artifacts: proposal, specs, design, contract, tasks. Each batch reviewed by a different LLM before freezing.

### 2.3 Data Contracts Layer ⬅ NEW
**Separa explícitamente el contrato de datos como artefacto independiente.** Cada tabla tiene un contrato versionado declarando schema, quality rules, PII classification y SLA. Plantilla en [`docs/data_contracts/template.md`](data_contracts/template.md).

### 2.4 Harness Layer
Framework runtime reusable (`framework/src/`). **Estrictamente separado** del código de feature. Versionado como Python wheel. Ver [ADR-005](docs/decisions/ADR-005-framework-separation.md).

### 2.5 Medallion Layer
Bronze (append-only, Auto Loader) → Silver (MERGE on PK, DLT expectations) → Gold (aggregations, Genie Space).

### 2.6 Orchestration + Promotion Layer ⬅ UPDATED
**Promoción explícita por ambientes**: dev (feature/*) → stg (main) → prod (tags). Cada ambiente con su propio catalog, cluster sizing y gates de promoción. Ver [`environment-promotion.md`](docs/runbooks/environment-promotion.md).

### 2.7 Agent Traceability Layer ⬅ NEW
**Cada ejecución del agente deja evidencia** en `run-log.md`: agente, modelo, comandos usados, decisiones tomadas, archivos modificados, resultado. Append-only audit trail. Ver [`agent-traceability.md`](docs/runbooks/agent-traceability.md).

### 2.8 Observability Layer ⬅ UPDATED
**Observabilidad integrada desde el inicio**, no como agregado posterior. Métricas estandarizadas en cada pipeline run. MLflow + UC Lineage + Quality Monitors + SQL Alerts. Ver [`observability.md`](docs/observability.md).

---

## 3. SDD Artifacts per Change (complete)

Cada change en `openspec/changes/<id>/` contiene hasta 8 artefactos:

| # | Artefacto | Fase | Frozen | Contenido |
|---|-----------|------|--------|-----------|
| 1 | `explore-brief.md` | sdd-explore | No | Rejected alternatives, mappings, data flows, open issues |
| 2 | `proposal.md` | sdd-propose | ✅ | Problem, scope, approach, risks, acceptance criteria |
| 3 | `specs/*.md` | sdd-spec | ✅ | RFC 2119 requirements, GIVEN/WHEN/THEN scenarios |
| 4 | `design.md` | sdd-design | ✅ | Mermaid diagram, DDL, partitioning, error handling |
| 5 | **`contract.md`** | sdd-contract | ✅ | Schema, quality rules, PII, SLA, lineage (⬅ NEW) |
| 6 | `tasks.md` | sdd-tasks | ✅ | Task breakdown with spec traceability |
| 7 | `review-log.md` | sdd-reflect | Append | Issues 🔴 Fixed, 🟡 Addressed, 🔴 Outstanding per batch |
| 8 | **`run-log.md`** | sdd-apply | Append | Agent, model, commands, decisions, result (⬅ NEW) |

### Batched creation order (with contract)

```
proposal → reflect → ❄️ → specs → reflect → ❄️ → design → reflect → ❄️ → contract → reflect → ❄️ → tasks → reflect → ❄️ → implement
```

---

## 4. SDD Workflow with Reflection Harness + Contract

```mermaid
flowchart TD
    EXPLORE[sdd-explore] --> BRIEF[explore-brief.md]
    BRIEF --> PROPOSE[sdd-propose\nproposal.md]
    PROPOSE --> R1[⬤ @sdd-reflector\nDifferent LLM]
    R1 -->|🔴| FIX1[Fix]
    FIX1 --> R1
    R1 -->|✅| F1[❄️ FREEZE proposal]
    F1 --> SPECS[sdd-spec\nspecs/*.md]
    SPECS --> R2[⬤ @sdd-reflector]
    R2 -->|🔴| FIX2[Fix]
    FIX2 --> R2
    R2 -->|✅| F2[❄️ FREEZE specs]
    F2 --> DESIGN[sdd-design\ndesign.md]
    DESIGN --> R3[⬤ @sdd-reflector]
    R3 -->|🔴| FIX3[Fix]
    FIX3 --> R3
    R3 -->|✅| F3[❄️ FREEZE design]
    F3 --> CONTRACT[sdd-contract\ncontract.md]
    CONTRACT --> R4[⬤ @sdd-reflector]
    R4 -->|🔴| FIX4[Fix]
    FIX4 --> R4
    R4 -->|✅| F4[❄️ FREEZE contract]
    F4 --> TASKS[sdd-tasks\ntasks.md]
    TASKS --> R5[⬤ @sdd-reflector]
    R5 -->|🔴| FIX5[Fix]
    FIX5 --> R5
    R5 -->|✅| APPLY[sdd-apply\n+ run-log.md]
    APPLY --> VERIFY[sdd-verify]
    VERIFY -->|PASS| ARCHIVE[sdd-archive]
    VERIFY -->|FAIL| APPLY
    ARCHIVE --> DONE[✅ Complete]

    style R1 fill:#c8a000,color:#000
    style R2 fill:#c8a000,color:#000
    style R3 fill:#c8a000,color:#000
    style R4 fill:#c8a000,color:#000
    style R5 fill:#c8a000,color:#000
    style F1 fill:#49a,color:#fff
    style F2 fill:#49a,color:#fff
    style F3 fill:#49a,color:#fff
    style F4 fill:#49a,color:#fff
    style DONE fill:#4a9,color:#fff
```

---

## 5. Environment Promotion Flow

```mermaid
flowchart LR
    F[feature/*] -->|PR + CI ✅| MAIN[main]
    MAIN -->|bundle validate ✅| DEV[DEV\ndeploy auto]
    DEV -->|smoke test ✅| STG[STG\ndeploy auto]
    STG -->|24h monitor ✅\nmanual approval| PROD[PROD\nmanual deploy]
    PROD -->|tag v*| DONE[✅ Released]
    
    style DEV fill:#666,color:#fff
    style STG fill:#c8a000,color:#000
    style PROD fill:#4a9,color:#fff
    style DONE fill:#49a,color:#fff
```

### Promotion Gates

| Gate | Dev → Staging | Staging → Production |
|---|---|---|
| CI | ruff + pytest + bundle validate | — |
| Deploy | Auto on PR merge | Manual + approval |
| Smoke test | Job runs in stg | — |
| Quality | — | Quality score ≥ 0.99 |
| Freshness | — | ≤ SLA threshold |
| Approval | PR reviewer | Data Lead (GitHub Environment) |

See [`docs/runbooks/environment-promotion.md`](docs/runbooks/environment-promotion.md).

---

## 6. Observability Stack (built-in)

| Component | Tool | Metrics |
|---|---|---|
| **Pipeline Metrics** | MLflow (`pipeline_run` CM) | `records_processed`, `quality_score`, `records_quarantined`, `duration_seconds` |
| **Data Lineage** | Unity Catalog (automatic) | Source → Bronze → Silver → Gold |
| **Quality Monitors** | UC Quality Monitors | Null rates, schema drift, freshness |
| **Alerts** | Databricks SQL Alerts | Quality score < 0.99, pipeline not run |
| **Dashboards** | AI/BI Dashboards | Pipeline Health, Data Quality, Freshness, Cost |
| **Incident Routing** | PagerDuty / Slack / Email | Pipeline failure, quality degradation |

See [`docs/observability.md`](docs/observability.md).

---

## 7. Agent Traceability

Each agent execution records evidence in `run-log.md`:

| Run | Agent | Phase | Commands | Files | Result |
|---|---|---|---|---|---|
| #1 | Claude Opus 4.5 | propose | `/sdd:propose` | proposal.md | ✅ |
| #2 | Kimi K2.6 | reflect | `@sdd-reflector` | — | ❌ 1🔴 |
| #3 | Claude Opus 4.5 | propose (fix) | fix per reflector | proposal.md | ✅ |
| #4 | Kimi K2.6 | reflect | `@sdd-reflector` | — | ✅ PASS |

See [`docs/runbooks/agent-traceability.md`](docs/runbooks/agent-traceability.md).

---

## 8. Medallion Data Flow

```mermaid
flowchart LR
    STORAGE[(Cloud Storage\nS3 / ADLS / GCS)] -->|Auto Loader| BRZ[Bronze\nappend-only]
    BRZ -->|Transform + MERGE| SLV[Silver\ncleaned + validated]
    SLV -->|Aggregate| GLD[Gold\nanalytics ready]
    BRZ -->|Quarantine| Q[Quarantine]
    SLV -->|Quarantine| Q
    
    SLV -->|COMMENT ON TABLE| GENIE[Genie Space\nNatural Language]
    GLD --> GENIE
    GLD --> BI[AI/BI Dashboards]
    GLD --> SERVING[Model Serving]

    style STORAGE fill:#666,color:#fff
    style BRZ fill:#c8a000,color:#000
    style SLV fill:#49a,color:#fff
    style GLD fill:#4a9,color:#fff
    style Q fill:#a00,color:#fff
```

---

## 9. Framework Separation (ADR-005)

```
✅ ALLOWED:  databricks/notebooks/ → imports → framework/src/
❌ FORBIDDEN: framework/src/ → imports → databricks/
```

Framework runtime (`framework/src/`) is a standalone Python wheel — strictly separated from feature code. See [ADR-005](docs/decisions/ADR-005-framework-separation.md).

---

## 10. Data Lake Connection Pattern

```
Storage Credential → External Location → External Table or Volume → Auto Loader
```

| Cloud | Credential Type | URL Scheme |
|---|---|---|
| AWS S3 | IAM Role ARN | `s3://` |
| Azure ADLS | Managed Identity | `abfss://` |
| Google GCS | Service Account Key | `gs://` |

---

## 11. Key Design Decisions (ADRs)

| ADR | Decision | Rationale |
|---|---|---|
| ADR-001 | DLT over custom streaming | Automatic checkpointing, expectations, lineage |
| ADR-002 | Unity Catalog as governance layer | Column-level masking, cross-workspace lineage |
| ADR-003 | Asset Bundles for deployment | Databricks-native, CI/CD friendly |
| ADR-004 | Reflection Harness in SDD | Cross-model review catches spec defects before code |
| ADR-005 | Framework separated from features | Versionable, testable, reusable — no circular deps |

---

## 12. CLI & Developer Experience

### `dbde` CLI (Python, click + rich)

Instalable como `pip install dbde-cli`. El heart del framework como **herramienta**, no solo template.

```
dbde
├── init          → Wizard de configuración
├── skills        → Install/update/list (AI Dev Kit + DBDE)
├── doctor        → Validación de salud del proyecto
├── sdd           → Propose, status, archive
└── deploy        → dev, staging, prod
```

### `.dbde.yaml` — Project Configuration

Schema validado con pydantic. Generado por `dbde init`, versionado en git. Unifica:
- Databricks workspace + Unity Catalog
- Agentes detectados + skills versions
- Reflection Harness config
- Quality gates thresholds
- Deployment strategy

### Skill Cross-Reference Registry

`skills/SKILL-REGISTRY.md` mapea cada DBDE skill (QUÉ + POR QUÉ) a su skill AI Dev Kit equivalente (CÓMO usar la API). Dos capas orquestadas:

```
DBDE Skills (architecture) → AI Dev Kit Skills (syntax)
medallion-architecture.md  → databricks-spark-declarative-pipelines
data-quality.md            → databricks-mlflow-evaluation
databricks-patterns.md     → databricks-bundles + databricks-jobs
```
