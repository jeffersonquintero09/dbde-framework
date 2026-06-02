# Agent Traceability Run-Log

> **Artefacto SDD**: `openspec/changes/<change-id>/run-log.md`  
> **Propósito**: Evidencia de cada ejecución del agente — contexto, decisiones, comandos usados y resultado  
> **Cuándo crearlo**: Durante la implementación (`sdd-apply`), append incremental

---

## ¿Por qué trazabilidad de agente?

Cada ejecución de un agente de IA en el SDD workflow debe dejar evidencia de:

- **Qué agente** ejecutó (modelo, versión, IDE)
- **Qué comandos** usó (slash commands, tools llamadas)
- **Qué decisiones** tomó y por qué
- **Qué artefactos** creó o modificó
- **Qué resultado** obtuvo (pass/fail/warnings)

Esto permite:
1. Auditar decisiones automatizadas
2. Reproducir sesiones para debugging
3. Comparar calidad entre diferentes modelos/agentes
4. Cumplir con requisitos de gobernanza de datos

---

## Plantilla

```markdown
# Run Log: <change-id>

---

## Run #1 — YYYY-MM-DD HH:MM UTC

| Field | Value |
|---|---|
| **Agent** | Claude Code (claude-opus-4-5) |
| **IDE** | VS Code |
| **Phase** | sdd-propose |
| **Commands used** | `/sdd:propose orders-bronze-ingestion` |
| **Tools called** | Read (AGENTS.md, system.md), Write (proposal.md), Grep (naming conventions) |
| **Files created** | `openspec/changes/20260602-orders-bronze/proposal.md` |
| **Files modified** | — |
| **Decisions made** | Scope limited to Bronze only; Silver/Gold deferred to separate change. Auto Loader chosen over batch read for schema evolution support. |
| **Issues encountered** | None |
| **Result** | ✅ proposal.md created |

---

## Run #2 — YYYY-MM-DD HH:MM UTC

| Field | Value |
|---|---|
| **Agent** | Kimi K2.6 (reflector) |
| **Phase** | sdd-reflect (batch: proposal) |
| **Commands used** | `@sdd-reflector` |
| **Tools called** | Read (proposal.md, explore-brief.md), Grep (review-log.md) |
| **Findings** | 🔴 Missing: PII columns not identified in scope. 🟡 Should add non-functional requirements. |
| **Result** | ⚖️ FAIL — 1 blocker |

---

## Run #3 — YYYY-MM-DD HH:MM UTC

| Field | Value |
|---|---|
| **Agent** | Claude Code (claude-opus-4-5) |
| **Phase** | sdd-propose (fix round 2) |
| **Commands used** | Fix proposal per reflector feedback |
| **Tools called** | Edit (proposal.md) |
| **Changes made** | Added PII classification table. Added non-functional requirements section. |
| **Result** | ✅ Fixes applied |

---

## 📊 Run Summary

| Run | Phase | Agent | Result |
|---|---|---|---|
| #1 | propose | Claude Opus 4.5 | ✅ |
| #2 | reflect | Kimi K2.6 | ❌ 1 blocker |
| #3 | propose (fix) | Claude Opus 4.5 | ✅ |
| #4 | reflect | Kimi K2.6 | ✅ PASS |
| #5 | apply | Claude Opus 4.5 | — |
```

---

## Reglas

1. **Cada ejecución de agente que modifique artefactos DEBE loguearse** en `run-log.md`
2. El log es **append-only** — nunca se editan entradas anteriores
3. Formato mínimo: timestamp, agente/modelo, fase, comandos, archivos afectados, resultado
4. El `run-log.md` se archiva junto con el change — es parte permanente del audit trail
5. Si un agente falla o encuentra issues, registrarlos con severidad

---

## Formato compacto (recomendado para sesiones largas)

```markdown
| # | Timestamp | Agent | Phase | Action | Files | Result |
|---|-----------|-------|-------|--------|-------|--------|
| 1 | 14:00 | Opus 4.5 | propose | Created proposal | proposal.md | ✅ |
| 2 | 14:05 | K2.6 | reflect | Reviewed proposal | — | ❌ 1🔴 |
| 3 | 14:10 | Opus 4.5 | propose | Fixed PII + NFR | proposal.md | ✅ |
| 4 | 14:12 | K2.6 | reflect | Re-reviewed | — | ✅ PASS |
```
