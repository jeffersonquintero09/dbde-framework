# DBDE Framework — Skill: SDD Workflow

## Spec-Driven Development para Data Engineering

Este skill guía el proceso completo de desarrollo spec-driven en el framework DBDE.

---

## Cuándo iniciar un nuevo change

Un change (cambio) es cualquier trabajo que:
- Agrega una nueva fuente de datos
- Modifica la lógica de transformación
- Crea una nueva capa gold o dataset analítico
- Modifica contratos de datos existentes
- Introduce nuevos jobs o pipelines

**Regla**: Todo change requiere `proposal.md` antes de cualquier código.

---

## Creación de un change ID

Formato: `<YYYYMMDD>-<kebab-name>`
Ejemplo: `20260602-orders-bronze-ingestion`

```
openspec/changes/20260602-orders-bronze-ingestion/
├─ proposal.md
├─ design.md
├─ tasks.md
├─ testing.md
└─ specs/
   └─ orders-ingestion.md
```

---

## Template: proposal.md

```markdown
# Proposal: <nombre del cambio>

**Change ID**: <id>
**Fecha**: <YYYY-MM-DD>
**Autor**: <nombre>
**Estado**: DRAFT | APPROVED | IMPLEMENTING | DONE

## Problema
<Descripción clara del problema de negocio o técnico>

## Objetivo
<Qué se logrará al completar este cambio>

## Alcance
### Incluye
- <item 1>
- <item 2>

### Excluye
- <item fuera de alcance>

## Impacto
- **Técnico**: <impacto en sistemas, pipelines, tablas>
- **De negocio**: <impacto en usuarios, reportes, SLA>

## Dependencias
- <sistema o dataset del que depende>

## Riesgos
| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| <riesgo> | Alta/Media/Baja | Alto/Medio/Bajo | <plan> |

## Criterios de aceptación
- [ ] <criterio verificable 1>
- [ ] <criterio verificable 2>
- [ ] Todas las pruebas pasan
- [ ] Datos validados en staging
- [ ] PR aprobado y mergeado
```

---

## Template: specs/<feature>.md

```markdown
# Spec: <nombre del feature>

**Change ID**: <id>
**Versión**: 1.0
**Estado**: DRAFT | REVIEWED | APPROVED

## Contexto
<Descripción del contexto de negocio y técnico>

## Requerimientos funcionales
| ID | Requerimiento | Prioridad |
|---|---|---|
| RF-01 | <requerimiento> | MUST / SHOULD / COULD |

## Requerimientos no funcionales
| ID | Requerimiento | Métrica |
|---|---|---|
| RNF-01 | Latencia de ingesta < 1 hora | SLA medido en job duration |

## Escenarios

### Escenario 1: Ingesta exitosa
```
GIVEN: Hay archivos nuevos en <ruta_fuente>
WHEN: El pipeline de ingesta se ejecuta
THEN: Los archivos son procesados y escritos en <tabla_bronze>
AND: El conteo de registros coincide con el fuente
AND: Los metadatos de trazabilidad (_ingested_at, _source_file) están presentes
```

### Escenario 2: Archivo malformado
```
GIVEN: Hay un archivo con formato inválido en <ruta_fuente>
WHEN: El pipeline de ingesta se ejecuta  
THEN: El archivo es enviado a cuarentena en <tabla_quarantine>
AND: Se registra la razón del fallo
AND: El pipeline continúa con los demás archivos
```

## Contrato de datos

### Entrada
| Campo | Tipo | Nullable | Descripción |
|---|---|---|---|
| order_id | STRING | NO | Identificador único |
| amount | DECIMAL | NO | Monto en USD |

### Salida (Bronze)
| Campo | Tipo | Nullable | Descripción |
|---|---|---|---|
| order_id | STRING | NO | Identificador único |
| amount | DECIMAL | NO | Monto en USD |
| _ingested_at | TIMESTAMP | NO | Timestamp de ingesta |
| _source_file | STRING | NO | Ruta del archivo origen |

## Particionado
- **Bronze**: `_ingested_date` (DATE derivada de _ingested_at)
- **Silver**: `order_date` (DATE del negocio)

## SLA
- Latencia máxima: 1 hora desde disponibilidad en fuente
- Disponibilidad: 99.5%
```

---

## Template: design.md

```markdown
# Design: <nombre>

**Change ID**: <id>

## Contexto actual
<Estado actual del sistema. Qué existe hoy.>

## Arquitectura propuesta

```mermaid
graph LR
    S3[S3 / ADLS] -->|Auto Loader| B[Bronze\norders_raw]
    B -->|DLT Pipeline| Si[Silver\norders]
    Si -->|Batch Job| G[Gold\ndaily_revenue]
    G -->|Genie Space| BI[BI / Análisis]
```

## Modelo de datos

### Tabla: bronze_sales.orders_raw
| Campo | Tipo | Descripción |
|---|---|---|
| ... | ... | ... |

## Estrategia de ejecución
- **Tipo**: DLT Pipeline / Databricks Job
- **Trigger**: Scheduled / Continuous
- **Compute**: Serverless / Job Cluster

## Observabilidad
- MLflow experiment: `/dbde-framework/<feature>`
- Métricas: rows_ingested, rows_rejected, quality_score
- Alertas: email on failure

## Seguridad y gobierno
- Catalog: main_{env}
- Permisos: data-engineers (write bronze), analysts (read gold)
- PII: columnas clasificadas con tags

## Decisiones de arquitectura
| Decisión | Alternativas | Razón |
|---|---|---|
| DLT sobre Jobs | Jobs simples | Mejor manejo de streaming y calidad integrada |
```

---

## Template: tasks.md

```markdown
# Tasks: <nombre>

**Change ID**: <id>

## Estado de progreso

### Fase: Especificación
- [x] T01: Crear proposal.md
- [x] T02: Crear spec formal
- [x] T03: Aprobar spec con stakeholders

### Fase: Diseño
- [ ] T04: Crear design.md
- [ ] T05: Definir contratos de datos
- [ ] T06: Validar modelo de datos

### Fase: Implementación
- [ ] T07: Implementar notebook 01_ingest.py
- [ ] T08: Implementar DLT pipeline bronze → silver
- [ ] T09: Implementar notebook 04_publish.py (gold)
- [ ] T10: Configurar Databricks Job en YAML
- [ ] T11: Crear Asset Bundle config

### Fase: Calidad
- [ ] T12: Implementar expectations en DLT
- [ ] T13: Crear pruebas unitarias del framework
- [ ] T14: Ejecutar prueba end-to-end en dev

### Fase: Despliegue
- [ ] T15: Desplegar en staging
- [ ] T16: Validar calidad de datos en staging
- [ ] T17: Crear PR con evidencia completa
- [ ] T18: Merge y despliegue en producción

## Trazabilidad
| Tarea | Spec Reference | Criterio de aceptación |
|---|---|---|
| T07 | RF-01, Escenario 1 | Datos en bronze_sales.orders_raw |
| T08 | RF-02, Escenario 2 | Cuarentena activa para errores |
```

---

## Template: testing.md

```markdown
# Testing: <nombre>

**Change ID**: <id>
**Fecha de ejecución**: <YYYY-MM-DD>

## Unit Tests

### framework/tests/test_pipeline_<feature>.py
| Test | Descripción | Estado |
|---|---|---|
| test_ingest_valid_files | Verifica ingesta de archivos válidos | PASS |
| test_ingest_invalid_files | Verifica cuarentena de archivos inválidos | PASS |
| test_merge_idempotent | Verifica idempotencia del upsert | PASS |

## Data Quality Tests

### Checks en staging
| Check | Tabla | Resultado | Valor esperado |
|---|---|---|---|
| null_check_order_id | silver_sales.orders | PASS | 0 nulos |
| unique_check_order_id | silver_sales.orders | PASS | 0 duplicados |
| row_count_check | silver_sales.orders | PASS | 1,234,567 filas |

## Integration Tests

### Pipeline end-to-end
- [ ] Archivo de prueba procesado en < 10 min
- [ ] Registro aparece en bronze después de ingesta
- [ ] Registro aparece en silver después de transformación
- [ ] Métricas visibles en MLflow

## Criterios de aceptación verificados
- [x] Todos los unit tests pasan
- [x] Quality checks pasan en staging
- [x] Pipeline end-to-end funciona
- [ ] Validación con stakeholder de negocio
- [ ] Aprobación de PR

## Evidencia
- MLflow Run ID: <run_id>
- Job Run ID: <job_run_id>
- Screenshots: <enlace>
```
