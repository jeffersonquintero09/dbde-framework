# Explore Brief Template — SDD Artifact

> **Artefacto SDD**: `openspec/changes/<change-id>/explore-brief.md`  
> **Cuándo crearlo**: Después de `sdd-explore`, ANTES de `sdd-propose`  
> **Tamaño máximo**: Media página (~40 líneas)  
> **Revisor**: `@sdd-reflector` (usa este brief como baseline para revisar proposal.md)

---

## Propósito

El explore-brief es el **checklist de diseño** contra el cual se verifican todos los artefactos posteriores. Captura lo que se discutió, lo que se descartó, y las decisiones de diseño tomadas durante la fase de exploración. Sin este documento, el historial de decisiones se pierde cuando el contexto de sesión se compacta o expira.

---

## Plantilla (obligatoria — completar TODOS los campos)

```markdown
# Explore Brief: <change-name>

**Date**: YYYY-MM-DD  
**Participants**: <who discussed this>  
**Status**: draft | complete  

---

## 1. Problem Statement
<!-- 1-2 sentences. What problem are we solving? Why now? -->
<Write here.>

---

## 2. Rejected Alternatives
<!-- List EVERY approach that was considered and rejected, with the reason. This is critical for future readers who might suggest the same thing. -->

| Alternative | Rejected Because |
|---|---|
| <alt 1> | <specific reason — not "too complex", explain WHY> |
| <alt 2> | <specific reason> |

---

## 3. Final Approach
<!-- The chosen approach with full detail. NO "e.g." — list everything explicitly. -->

### 3.1 Labels / Dimensions / Tags
<!-- Complete enumeration. If there are 12 status values, list all 12. No "e.g." or "etc." -->
| Dimension | Allowed Values |
|---|---|
| <dimension 1> | <value1>, <value2>, <value3> |
| <dimension 2> | <value1>, <value2> |

### 3.2 Mapping Table
<!-- If the feature involves mapping between systems/entities, specify EVERY mapping row. -->
| Source Field | Target Column | Transform Rule | Notes |
|---|---|---|---|
| <src> | <tgt> | <rule> | <notes> |

### 3.3 Cross-Module Data Flow
<!-- Who calls whom? What parameters? What direction? -->
| Caller Module | Called Module | Parameters Passed | Direction |
|---|---|---|---|
| <module A> | <module B> | <param list> | A → B |

### 3.4 Dependencies
<!-- What must exist or be completed before this feature can be implemented? -->
| Dependency | Type | Status | Owner |
|---|---|---|---|
| <name> | external / internal / data | ready / pending / blocked | <team> |

---

## 4. Known Open Issues
<!-- Issues that were discussed but NOT resolved. They will be addressed in a future change or during design. -->
- [ ] <issue 1>
- [ ] <issue 2>

---

## 5. Affected Layers
<!-- Which medallion layers / platform components does this touch? -->
- [ ] Bronze  — <what changes>
- [ ] Silver  — <what changes>
- [ ] Gold    — <what changes>
- [ ] MCP     — <what changes>
- [ ] Genie   — <what changes>

---

## 6. Out of Scope (explicit)
<!-- What is explicitly NOT included in this change? Prevents scope creep and sets expectations. -->
- <item 1>
- <item 2>

---

## 7. Acceptance Criteria (draft)
<!-- High-level criteria that will be refined in specs. Each criterion must be testable. -->
| ID | Criterion | How to Verify |
|---|---|---|
| AC-01 | <criterion> | <verification method> |
| AC-02 | <criterion> | <verification method> |
```

---

## Reglas estrictas

| # | Regla | Razón |
|---|---|---|
| 1 | **NO usar "e.g." ni "etc."** | Cada lista debe ser exhaustiva. "e.g." deja decisiones sin documentar. |
| 2 | **Rejected alternatives es obligatorio** | Si no hay alternativas rechazadas, escribir "None — only one approach considered. Reason: <why>" |
| 3 | **Mapping table NO puede tener columnas TBD** | Si un mapping no está definido, va en §4 "Known Open Issues" |
| 4 | **Tamaño máximo: media página** | Si es más largo, la decisión no está madura — seguir explorando |
| 5 | **Se crea ANTES de proposal.md** | El brief es el input del proposal, no un afterthought |
| 6 | **Se versiona en git** | Es parte del change folder — se archiva con el resto de artefactos |

---

## Ejemplo mínimo (orders ingestion)

```markdown
# Explore Brief: orders-bronze-ingestion

**Date**: 2026-06-02 | **Participants**: Data Eng Team | **Status**: complete

## 1. Problem Statement
Orders arrive as JSON files in S3 but have no automated ingestion pipeline. Current manual process causes 4-hour data delay.

## 2. Rejected Alternatives
| Alternative | Rejected Because |
|---|---|
| Kafka Connect | Source system doesn't support Kafka; would require middleware we don't maintain |
| Batch COPY INTO | Doesn't handle schema evolution; would break on new JSON fields |

## 3. Final Approach
### 3.1 Labels
| Dimension | Allowed Values |
|---|---|
| order_status | confirmed, shipped, delivered, cancelled, returned |
| currency | USD, EUR, GBP, MXN, COP |

### 3.3 Cross-Module Data Flow
| Caller | Called | Parameters | Direction |
|---|---|---|---|
| 01_ingest | Auto Loader | source_path, schema_hints, checkpoint_path | → |
| 01_ingest | DataQualityRunner | bronze_standard_checks | → |

## 4. Known Open Issues
- [ ] Schema evolution strategy for nested JSON fields (deferred to ADR-006)

## 5. Affected Layers
- [x] Bronze — new table bronze_sales.orders_raw
- [ ] Silver — not in scope
- [ ] Gold — not in scope

## 6. Out of Scope
- Silver and Gold transformations
- Real-time streaming (batch only for now)

## 7. Acceptance Criteria
| AC-01 | orders_raw populated daily by 05:00 UTC | Check MLflow run timestamp |
| AC-02 | Malformed records routed to quarantine | Query quarantine table |
```
