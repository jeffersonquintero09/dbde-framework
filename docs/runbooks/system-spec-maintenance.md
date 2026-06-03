# System Specification Maintenance — Process Guide

> **Archivo**: `openspec/specs/system.md`  
> **Propósito**: Spec viva del sistema completo — la fuente de verdad que todo agente lee  
> **Owner**: Data Engineering Chapter  
> **Review cycle**: Cada merge a main que modifique `openspec/`

---

## ¿Qué es system.md?

`openspec/specs/system.md` es la **spec viva del sistema completo**. A diferencia de las specs incrementales en `openspec/changes/<id>/specs/`, esta describe el estado actual del sistema como un todo. Todo agente DEBE leer este archivo antes de trabajar.

Si system.md queda sin mantenimiento, pierde valor en semanas. Este documento define el proceso para mantenerlo actualizado.

---

## Cuándo se actualiza system.md

### Disparadores automáticos (debe actualizarse)

| Disparador | Sección a actualizar | Quién |
|---|---|---|
| Se crea un nuevo dominio (ej. `bronze_finance`) | §6 Dominios de datos activos | Agente que implementó el change |
| Se aprueba un nuevo ADR | §8 Decisiones de arquitectura | Data Lead |
| Se cambia una convención de nomenclatura | §3 Convenciones del sistema | Data Lead |
| Se agrega/elimina un agente soportado | §arquitectura (README + AGENTS.md) | Framework maintainer |
| Cambia un SLA del sistema | §9 SLA del sistema | Data Lead + Consumers |
| Se modifica el SDD workflow | §2.3 SDD Workflow | Framework maintainer |

### Disparadores por change (el agente debe preguntar)

Al final de cada `sdd-archive`, el agente DEBE verificar:

```
¿Este change modificó algo que deba reflejarse en system.md?
  - ¿Nuevo dominio? → §6
  - ¿Nuevo ADR? → §8
  - ¿Cambio en convenciones? → §3
  - ¿Nuevo consumer de datos? → §2.2
```

Si la respuesta es SÍ a cualquiera, el agente actualiza system.md ANTES de archivar el change.

---

## Template de system.md (mínimo requerido)

```markdown
# DBDE Framework — System Specification (Living Document)

**Versión**: X.Y.Z
**Fecha**: YYYY-MM-DD
**Estado**: ACTIVE
**Owner**: <team>
**Last updated by**: <change-id>

Este documento es la especificación viva del sistema DBDE Framework.
Debe mantenerse actualizado a medida que el sistema evoluciona.
Cada change debe referenciar y actualizar las secciones relevantes.

---

## 1. Visión del sistema

<1-2 párrafos. Qué es, por qué existe, principios fundamentales.>

### Principios fundamentales

1. <principle 1>
2. <principle 2>
...

---

## 2. Arquitectura del sistema

### 2.1 Capas

<ASCII or Mermaid diagram showing the current 9-layer architecture>

### 2.2 Flujo de datos estándar

```
Fuente Externa → Auto Loader → Bronze (raw) → Silver (cleaned) → Gold (analytics) → Consumers
```

Consumers: <list active consumers>

### 2.3 SDD Workflow

<Current workflow with Reflection Harness + Data Contracts>

---

## 3. Convenciones del sistema

### 3.1 Nomenclatura de catálogos
| Ambiente | Catalog |
|---|---|
| dev | <org>_dev |
| staging | <org>_stg |
| prod | <org>_prod |

### 3.2 Nomenclatura de schemas
| Capa | Schema |
|---|---|
| Bronze | bronze_<domain> |
| Silver | silver_<domain> |
| Gold | gold_<domain> |
| Quarantine | quarantine_<domain> |

### 3.3 Nomenclatura de tablas
| Capa | Patrón | Ejemplo |
|---|---|---|
| Bronze | <catalog>.bronze_<domain>.<source>_raw | main_prod.bronze_sales.orders_raw |
| Silver | <catalog>.silver_<domain>.<entity> | main_prod.silver_sales.orders |
| Gold | <catalog>.gold_<domain>.<dataset> | main_prod.gold_sales.daily_revenue |

---

## 4. Contratos de datos base

### 4.1 Columnas de auditoría (obligatorias)
| Columna | Tipo | Capa | Descripción |
|---|---|---|---|
| _ingested_at | TIMESTAMP | Bronze | Timestamp de ingesta |
| _source_file | STRING | Bronze | Ruta del archivo origen |
| _processed_at | TIMESTAMP | Silver/Gold | Timestamp de transformación |
| _pipeline_version | STRING | Silver/Gold | Versión del pipeline |

### 4.2 Contrato mínimo de calidad (Silver)
- PK: NOT NULL y UNIQUE
- Tipos: conformados al schema declarado
- Fechas: rango válido
- Valores de dominio: validados contra catálogos

---

## 5. Ambientes y promoción

### 5.1 Ambientes
| Ambiente | Catalog | Branch | Schedule |
|---|---|---|---|
| dev | <org>_dev | feature/* | Manual |
| staging | <org>_stg | main | 06:00 UTC |
| prod | <org>_prod | tags v* | 04:00 UTC |

### 5.2 Gates de promoción
| Gate | Dev → Staging | Staging → Prod |
|---|---|---|
| CI | ruff + pytest + bundle validate | — |
| Deploy | Auto on merge | Manual + approval |
| Quality | — | ≥ 0.99 |
| Freshness | — | ≤ SLA |

---

## 6. Dominios de datos activos

| Dominio | Bronze | Silver | Gold | Estado | Change |
|---|---|---|---|---|---|
| sales | bronze_sales.orders_raw | silver_sales.orders | gold_sales.daily_revenue | ACTIVE | 20260602-orders |

---

## 7. Registro de cambios del sistema

| Change ID | Descripción | Fecha | Autor |
|---|---|---|---|
| <id> | <desc> | YYYY-MM-DD | <author> |

---

## 8. Decisiones de arquitectura vigentes

| ID | Decisión | Fecha | Documento |
|---|---|---|---|
| ADR-001 | DLT para streaming | 2026-06-02 | docs/decisions/ADR-001.md |
| ... | ... | ... | ... |

---

## 9. SLA del sistema

| Métrica | Target | Measurement |
|---|---|---|
| Bronze freshness | 05:00 UTC | MLflow metric |
| Silver freshness | 06:00 UTC | MLflow metric |
| Quality score | ≥ 0.99 | DataQualityRunner |
| Pipeline success rate | ≥ 99.5% | Databricks Jobs |
```

---

## Proceso de actualización

```
sdd-archive → verificar triggers → ¿system.md necesita cambios?
  ├── NO  → archivar change normalmente
  └── SÍ  → actualizar system.md → commit "docs: update system.md for <change-id>" → archivar change
```

### Commit message convention

```
docs(system): update system.md for <change-id>

- Added domain <domain> to §6
- Registered ADR-00X in §8
- Updated consumer list in §2.2
```

---

## Verificación periódica

El `dbde doctor` verifica:

- [ ] `openspec/specs/system.md` existe y es parseable
- [ ] §6 Dominios coincide con schemas en Unity Catalog (dev)
- [ ] §8 ADRs existen como archivos en `docs/decisions/`
- [ ] §5 Ambientes coinciden con targets en `databricks.yml`
- [ ] Fecha de última actualización < 30 días

```bash
dbde doctor --check-system-spec
```

---

## Anti-patrones

| ❌ No hacer | ✅ Hacer |
|---|---|
| Actualizar system.md solo en memoria | Commitear los cambios a git |
| Dejar §6 con "(template)" indefinidamente | Registrar dominios apenas se crean |
| Esperar al release para actualizar | Actualizar en cada merge a main |
| Escribir "varios dominios" sin enumerar | Listar TODOS los dominios activos |
| No versionar system.md | Incrementar la versión en cada cambio |
