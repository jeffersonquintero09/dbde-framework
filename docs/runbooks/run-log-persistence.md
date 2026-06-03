# Run-Log Cross-Session Persistence

> **Artefacto SDD**: `openspec/changes/<change-id>/run-log.md`  
> **Propósito**: Trazabilidad completa de ejecuciones de agentes entre sesiones  
> **Persistencia**: Archivo en git (openspec mode) + opcionalmente Engram memory (hybrid mode)

---

## ¿Por qué cross-session persistence?

El `run-log.md` es un archivo que crece incrementalmente durante la implementación de un change. El problema: cada sesión de agente tiene un contexto fresco. Si el run-log no persiste entre sesiones, la trazabilidad se rompe.

### Solución: File-based persistence con append-only

El run-log es un archivo markdown en `openspec/changes/<change-id>/run-log.md`. Cada ejecución de agente **appendea** una entrada sin modificar las anteriores. Como está en git, sobrevive a cualquier compactación de contexto.

---

## Estructura del run-log.md

```markdown
# Run Log: <change-id>

> **Change**: <change-id>  
> **Created**: YYYY-MM-DD HH:MM UTC  
> **Status**: in-progress | completed  
> **Total runs**: <N>

---

## 📊 Run Summary

| # | Timestamp | Agent | Phase | Action | Files | Result |
|---|-----------|-------|-------|--------|-------|--------|
| 1 | 14:00 | Opus 4.5 | propose | Created | proposal.md | ✅ |
| 2 | 14:05 | K2.6 | reflect | Reviewed | — | ❌ 1🔴 |
| 3 | 14:10 | Opus 4.5 | propose | Fixed | proposal.md | ✅ |
| 4 | 14:12 | K2.6 | reflect | Re-reviewed | — | ✅ PASS |
| 5 | 14:15 | Opus 4.5 | apply | Implemented | 01_ingest.py | ✅ |

---

<!-- ⬇ APPEND BELOW THIS LINE ⬇ -->

## Run #1 — 2026-06-02 14:00 UTC

| Field | Value |
|---|---|
| **Agent** | Claude Code (claude-opus-4-5) |
| **IDE** | VS Code |
| **Phase** | sdd-propose |
| **Commands used** | `/sdd:propose orders-bronze-ingestion` |
| **Tools called** | Read (AGENTS.md, system.md, explore-brief.md), Write (proposal.md), Grep (naming conventions) |
| **Files created** | `openspec/changes/20260602-orders-bronze/proposal.md` |
| **Files modified** | — |
| **Files deleted** | — |
| **Decisions made** | Scope: Bronze only. Silver/Gold deferred. Auto Loader over COPY INTO for schema evolution. |
| **Issues encountered** | None |
| **Errors / Warnings** | None |
| **Result** | ✅ proposal.md created successfully |

---

## Run #2 — 2026-06-02 14:05 UTC

| Field | Value |
|---|---|
| **Agent** | Kimi K2.6 (reflector, different LLM) |
| **Phase** | sdd-reflect (batch: proposal) |
| **Commands used** | `@sdd-reflector` |
| **Tools called** | Read (proposal.md, explore-brief.md, system.md, AGENTS.md), Grep (review-log.md) |
| **Findings** | 🔴 PII columns not identified in scope table. 🟡 Missing non-functional requirements. |
| **Result** | ⚖️ FAIL — 1 blocker. Verdict: fix required before freeze. |
```

---

## API mínima para agentes

El framework runtime expone helpers para que los agentes no tengan que construir el markdown manualmente:

```python
from framework.src.logging import RunLogger

logger = RunLogger(change_path="openspec/changes/20260602-orders-bronze")

# Iniciar un run
run = logger.start_run(
    agent="Claude Code",
    model="claude-opus-4-5",
    ide="VS Code",
    phase="sdd-propose",
    commands=["/sdd:propose orders-bronze-ingestion"],
)

# Registrar acciones
run.log_file_created("openspec/changes/20260602-orders-bronze/proposal.md")
run.log_decision("Scope limited to Bronze only. Silver/Gold deferred.")
run.log_tool_call("Read", "AGENTS.md")

# Finalizar
run.complete(status="success")  # o run.complete(status="failed", error="...")
```

### Output generado automáticamente

```markdown
## Run #3 — 2026-06-02 14:15 UTC

| Field | Value |
|---|---|
| **Agent** | Claude Code (claude-opus-4-5) |
| **IDE** | VS Code |
| **Phase** | sdd-propose |
| **Commands used** | /sdd:propose orders-bronze-ingestion |
| **Files created** | openspec/changes/20260602-orders-bronze/proposal.md |
| **Decisions made** | Scope limited to Bronze only. Silver/Gold deferred. |
| **Result** | ✅ success |
```

---

## Persistencia entre sesiones

### Modo 1: File-based (default, recomendado para equipos)

El run-log es un archivo en `openspec/changes/<change-id>/run-log.md`. Se commitea a git con cada cambio.

```bash
git add openspec/changes/20260602-orders-bronze/run-log.md
git commit -m "run-log: record sdd-propose + reflect for orders-bronze"
```

### Modo 2: Hybrid (file + Engram memory)

Si el proyecto usa modo `hybrid`, el run-log también se persiste en Engram:

```
mem_save(
  title: "run-log/{change-id}",
  topic_key: "run-log/{change-id}",
  type: "traceability",
  project: "{project}",
  content: "{run-log markdown}"
)
```

Esto permite que agentes en diferentes sesiones recuperen el historial completo sin depender solo del filesystem.

### Modo 3: Agent callback automático

El agente orquestador DEBE appender al run-log después de cada fase:

```python
# Pseudocódigo — implementado en el orchestrator de cada IDE
def execute_phase(phase_name, change_id):
    run = RunLogger(change_id).start_run(...)
    try:
        result = phase_agent.execute()
        run.complete("success")
    except Exception as e:
        run.complete("failed", error=str(e))
    # Append al run-log.md automáticamente
    run.persist()
```

---

## Reglas

1. **Append-only**: Nunca se editan entradas anteriores. Si un run fue incorrecto, se registra un nuevo run que lo corrige.
2. **Mínimo requerido**: Timestamp, agente/modelo, fase, archivos afectados, resultado.
3. **Se commitea con el change**: El run-log es parte del change folder.
4. **Se archiva con el change**: Cuando el change se mueve a `archive/`, el run-log va con él.
5. **No reemplaza review-log.md**: Review-log = calidad de artefactos. Run-log = trazabilidad de ejecución.
