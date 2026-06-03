# Engram Memory — Gentle AI Integration

> **Fuente**: [Gentleman-Programming/gentle-ai](https://github.com/Gentleman-Programming/gentle-ai) — `internal/assets/skills/_shared/engram-convention.md`  
> **Repo**: [Gentleman-Programming/engram](https://github.com/Gentleman-Programming/engram) — SQLite + FTS5 persistent memory MCP server  
> **Integración DBDE**: Persistencia de artefactos SDD entre sesiones de agente, modo `hybrid`

---

## ¿Qué es Engram?

Engram es un servidor MCP que proporciona **memoria persistente cross-session** para agentes de IA. Almacena el contexto de proyecto, artefactos SDD, y conversaciones en una base de datos SQLite con búsqueda full-text (FTS5).

### Capacidades clave

| Capacidad | Descripción |
|---|---|
| `mem_save` | Guarda un artefacto con `topic_key` único — soporta upserts |
| `mem_search` | Búsqueda full-text con FTS5 — devuelve previews de 300 caracteres |
| `mem_get_observation` | Recupera el contenido completo de un artefacto por ID |
| `mem_context` | Carga automáticamente el contexto relevante del proyecto actual |
| `mem_session_summary` | Compacta la sesión actual para preservar contexto entre sesiones |
| `projects consolidate` | Corrige drift de nombres de proyecto (CLI) |

---

## Modos de persistencia SDD con Engram

El DBDE Framework soporta **3 modos** de persistencia de artefactos, definidos en `.dbde.yaml`:

```yaml
sdd:
  artifact_mode: openspec  # openspec | hybrid | engram
```

### Modo `openspec` (default — equipos)

Los artefactos se escriben como archivos markdown en `openspec/changes/<change-id>/`. Commiteables, compartibles, y con historia de git completa.

**Ventaja**: Revisable en PRs. **Desventaja**: No sobrevive a compactación de contexto entre sesiones del mismo agente.

### Modo `engram` (solo — iteración rápida)

Los artefactos viven ÚNICAMENTE en Engram memory. Nada se escribe al filesystem.

**Ventaja**: Rapidísimo — sin I/O de archivos. **Desventaja**: No compartible con el equipo, no hay git history.

### Modo `hybrid` (recomendado para producción — DBDE Framework)

Los artefactos se escriben en **ambos**: filesystem (`openspec/`) + Engram memory.

**Ventaja**: Lo mejor de ambos mundos. Archivos para PRs + Engram para recuperación cross-session.

---

## Formato de topic_keys en Engram

Basado en la convención de [gentle-ai](https://github.com/Gentleman-Programming/gentle-ai):

| Artefacto SDD | topic_key Engram |
|---|---|
| Project context | `sdd-init/{project}` |
| Explore brief | `sdd/{change-name}/explore` |
| Proposal | `sdd/{change-name}/proposal` |
| Specs | `sdd/{change-name}/spec` |
| Design | `sdd/{change-name}/design` |
| Contract | `sdd/{change-name}/contract` |
| Tasks | `sdd/{change-name}/tasks` |
| Apply progress | `sdd/{change-name}/apply-progress` |
| Verify report | `sdd/{change-name}/verify-report` |
| Archive report | `sdd/{change-name}/archive-report` |
| Run log | `run-log/{change-name}` |
| DAG state | `sdd/{change-name}/state` |

---

## Flujo híbrido en DBDE Framework

```
sdd-propose termina
  ├── Escribe proposal.md en openspec/changes/<change-id>/
  └── mem_save(topic_key="sdd/{change-name}/proposal", content="...")

sdd-reflect comienza (nueva sesión, contexto fresco)
  ├── mem_search("sdd/{change-name}/proposal") → recupera preview
  ├── mem_get_observation(id) → recupera contenido completo
  └── Revisa + produce review-log

sdd-apply comienza (otra sesión más)
  ├── mem_search("sdd/{change-name}/tasks") → recupera tasks
  ├── mem_search("sdd/{change-name}/design") → recupera design
  ├── mem_search("sdd/{change-name}/spec") → recupera spec
  └── Implementa con contexto completo
```

---

## Configuración de Engram

### Instalación

```bash
# Clonar e instalar el servidor MCP de Engram
git clone https://github.com/Gentleman-Programming/engram.git
cd engram
pip install -e .

# Registrar en el agente como MCP server
# Para Claude Code (claude_desktop_config.json):
{
  "mcpServers": {
    "engram": {
      "command": "python",
      "args": ["-m", "engram.server"],
      "env": {
        "ENGRAM_HOME": "~/.engram"
      }
    }
  }
}
```

### Uso con DBDE Framework

```bash
# El agente automáticamente detecta el modo de artifact_mode
# y persiste en Engram cuando está en modo hybrid o engram

# Verificar artefactos guardados:
engram search "sdd/orders-bronze"

# Consolidar nombres de proyecto (si hay drift):
engram projects consolidate
```

---

## Integración con el Reflection Harness

El Reflection Harness se beneficia directamente de Engram:

1. **El reflector lee artefactos frozen desde Engram** — no depende del filesystem
2. **review-log.md se persiste en ambos** — filesystem para PR + Engram para la próxima ronda
3. **run-log.md se persiste en Engram** — trazabilidad cross-session

```python
# Pseudocódigo: el reflector recupera artefactos frozen desde Engram
def get_frozen_artifacts(change_name):
    artifacts = {}
    for artifact_type in ["proposal", "spec", "design", "contract", "tasks"]:
        result = mem_search(f"sdd/{change_name}/{artifact_type}")
        if result:
            artifacts[artifact_type] = mem_get_observation(result.id)
    return artifacts
```

---

## Referencias

| Fuente | Enlace |
|---|---|
| **Gentle AI (gentle-ai)** | [github.com/Gentleman-Programming/gentle-ai](https://github.com/Gentleman-Programming/gentle-ai) — SDD orchestration, Engram integration |
| **Engram Memory** | [github.com/Gentleman-Programming/engram](https://github.com/Gentleman-Programming/engram) — MCP server, SQLite + FTS5 |
| **Engram Convention** | `internal/assets/skills/_shared/engram-convention.md` en gentle-ai |
| **DBDE SDD Workflow** | `skills/sdd-workflow/SKILL.md` |
| **DBDE .dbde.yaml** | `.dbde.yaml` — `sdd.artifact_mode` |
