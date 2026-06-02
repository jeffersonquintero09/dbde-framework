# DBDE Framework — System Specification (Living Document)

**Versión**: 1.0.0
**Fecha**: 2026-06-02
**Estado**: ACTIVE

Este documento es la especificación viva del sistema DBDE Framework. Debe mantenerse actualizado a medida que el sistema evoluciona. Cada change debe referenciar y actualizar las secciones relevantes.

---

## 1. Visión del sistema

DBDE Framework es una plataforma de Data Engineering sobre Databricks que permite construir soluciones end-to-end de forma controlada, auditable y repetible, usando agentes de IA como co-desarrolladores.

### Principios fundamentales

1. **Spec-first**: toda implementación requiere especificación formal aprobada
2. **Trazabilidad**: de requisito a código a prueba a producción
3. **Reutilización**: el runtime del framework se separa de la lógica de negocio
4. **Calidad integrada**: validación como parte del pipeline, no como paso posterior
5. **Gobernanza by design**: Unity Catalog, lineage y clasificación desde el inicio

---

## 2. Arquitectura del sistema

### 2.1 Capas

```
┌─────────────────────────────────────────────────────┐
│                  Capa de Agentes                    │
│  CLAUDE.md / AGENTS.md / .cursor/ / opencode.json   │
├─────────────────────────────────────────────────────┤
│               Capa de Especificación                │
│        openspec/changes/ / openspec/specs/          │
├─────────────────────────────────────────────────────┤
│             Capa de Harness (Framework)             │
│   framework/src/config.py  pipeline.py  quality.py  │
├─────────────────────────────────────────────────────┤
│              Capa de Medallion (Datos)              │
│        Bronze → Silver → Gold (Delta Lake)          │
├─────────────────────────────────────────────────────┤
│         Capa de Orquestación y Despliegue           │
│    DLT Pipelines / Databricks Jobs / Asset Bundles  │
├─────────────────────────────────────────────────────┤
│           Capa de Observabilidad y Gobierno         │
│    MLflow / Unity Catalog Lineage / Data Quality    │
└─────────────────────────────────────────────────────┘
```

### 2.2 Flujo de datos estándar

```
Fuente Externa → Auto Loader → Bronze (raw) → DLT Silver (cleaned) → Gold (analytics) → Consumers
```

Consumers: Genie Space, AI/BI Dashboards, Model Serving, Databricks Apps

### 2.3 SDD Workflow con Reflection Harness

El SDD workflow sigue el patrón **plan-execute + reflection**, con creación y revisión de artefactos en lotes:

```
Explore → explore-brief → Propose → Reflect → Design → Reflect → Specs → Reflect → Tasks → Reflect → Apply → Verify → Archive
                                                                                                                  ↑________↓
                                                                                                                (re-apply)
```

**Batched Freeze**: Los artefactos se crean uno a la vez, se revisan con `@sdd-reflector` (que usa un LLM diferente), y se congelan antes de pasar al siguiente:

| Batch | Artefacto | Revisa contra | Agente revisor |
|---|---|---|---|
| 1 | `proposal.md` | `explore-brief.md` | `@sdd-reflector` |
| 2 | `design.md` | frozen proposal | `@sdd-reflector` |
| 3 | `specs/*.md` | frozen proposal + design | `@sdd-reflector` |
| 4 | `tasks.md` | all frozen artifacts | `@sdd-reflector` |

**Reglas del Reflection Harness**:
- MAX_ROUNDS = 5: Si un lote no pasa en 5 rondas → escalar a humano
- Single-round pass: Si no hay 🔴 Outstanding → freeze inmediato
- Frozen = inmutable: Solo se permiten adiciones declarativas a artefactos frozen
- Reflector usa LLM DIFERENTE al agente principal
- Cada ronda de review se loguea en `review-log.md`

**Artefactos nuevos por change**:
- `explore-brief.md` — Resumen de la exploración (media página)
- `review-log.md` — Historial de rondas de revisión por lote

Implementado en: `skills/sdd-workflow/SKILL.md`, `skills/sdd-reflection/SKILL.md`

---

## 3. Convenciones del sistema

### 3.1 Nomenclatura de catálogos

| Ambiente | Catalog |
|---|---|
| Development | `<org>_dev` |
| Staging | `<org>_stg` |
| Production | `<org>_prod` |

### 3.2 Nomenclatura de schemas

| Capa | Schema |
|---|---|
| Bronze | `bronze_<domain>` |
| Silver | `silver_<domain>` |
| Gold | `gold_<domain>` |
| Cuarentena | `quarantine_<domain>` |

### 3.3 Nomenclatura de tablas

| Tipo | Patrón |
|---|---|
| Raw / Bronze | `<source>_raw` |
| Silver conformed | `<entity>` |
| Gold aggregate | `<metric>_<grain>` (ej: `daily_revenue`) |
| Temporal | `<table>_tmp` (debe limpiarse) |
| Cuarentena | `<table>_quarantine` |

### 3.4 Particionado estándar

| Capa | Estrategia |
|---|---|
| Bronze | `_ingested_date` (DATE) |
| Silver | Clave de fecha del negocio |
| Gold | Sin partición o por dimensión principal |

---

## 4. Contratos de datos base

### 4.1 Columnas de auditoría (obligatorias en todas las tablas)

| Columna | Tipo | Capa | Descripción |
|---|---|---|---|
| `_ingested_at` | TIMESTAMP | Bronze | Timestamp de ingesta en el sistema |
| `_source_file` | STRING | Bronze | Ruta del archivo origen |
| `_ingested_date` | DATE | Bronze | Fecha de partición |
| `_processed_at` | TIMESTAMP | Silver | Timestamp de transformación |
| `_pipeline_version` | STRING | Silver/Gold | Versión del pipeline que generó el dato |
| `_is_current` | BOOLEAN | Silver (SCD2) | Indica si el registro es el vigente |

### 4.2 Contrato mínimo de calidad (Silver)

Todo dataset silver debe satisfacer:
- Clave primaria: NOT NULL y UNIQUE
- Tipos de datos: conformados al schema declarado
- Fechas: rango válido (no futuro extremo, no prehistórico)
- Valores de dominio: validados contra catálogos

---

## 5. Ambientes y promoción

### 5.1 Ambientes

| Ambiente | Propósito | Branch |
|---|---|---|
| dev | Desarrollo activo | `feature/*` |
| staging | Validación pre-producción | `main` |
| production | Producción | tags `v*` |

### 5.2 Reglas de promoción

- Dev → Staging: PR aprobado + unit tests passing
- Staging → Prod: quality checks passing + data validation + aprobación manual

---

## 6. Dominios de datos activos

| Dominio | Schema Bronze | Schema Silver | Schema Gold | Estado |
|---|---|---|---|---|
| (template) | `bronze_<domain>` | `silver_<domain>` | `gold_<domain>` | TEMPLATE |

*Cada feature añade una fila a esta tabla.*

---

## 7. Registro de cambios del sistema

| Change ID | Descripción | Estado | Fecha |
|---|---|---|---|
| (vacío inicial) | — | — | — |

*Cada change aprobado se registra aquí.*

---

## 8. Decisiones de arquitectura vigentes

| ID | Decisión | Fecha | Registrado en |
|---|---|---|---|
| ADR-001 | Usar DLT para pipelines de streaming | 2026-06-02 | `docs/decisions/ADR-001-dlt-streaming.md` |
| ADR-002 | Unity Catalog como único sistema de gobierno | 2026-06-02 | `docs/decisions/ADR-002-unity-catalog.md` |
| ADR-003 | Asset Bundles para todos los despliegues | 2026-06-02 | `docs/decisions/ADR-003-asset-bundles.md` |
| ADR-004 | Reflection Harness en SDD | 2026-06-02 | `skills/sdd-reflection/SKILL.md` — Revisión cross-model de artefactos SDD antes de implementación |
| ADR-005 | Framework runtime separado del feature code | 2026-06-02 | `docs/decisions/ADR-005-framework-separation.md` — Framework versionable como wheel, sin dependencias circulares |

---

## 9. SLA del sistema

| Métrica | Target |
|---|---|
| Latencia de ingesta (batch) | < 1 hora |
| Latencia de ingesta (streaming) | < 5 minutos |
| Disponibilidad de pipelines | 99.5% |
| Frescura de datos gold | < 2 horas |
| Tiempo de detección de fallos | < 15 minutos |

---

## 10. Componentes del framework runtime

| Componente | Archivo | Responsabilidad |
|---|---|---|
| Config | `framework/src/config.py` | Configuración por ambiente |
| Pipeline | `framework/src/pipeline.py` | Orquestación medallion |
| Quality | `framework/src/quality.py` | Validación de datos |
| Logging | `framework/src/logging.py` | Observabilidad y trazabilidad |
| Contracts | `framework/src/contracts.py` | Esquemas y contratos |
