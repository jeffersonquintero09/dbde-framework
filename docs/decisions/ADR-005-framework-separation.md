# ADR-005: Framework Runtime Separated from Feature Code

**Status**: Accepted
**Date**: 2026-06-02
**Author**: DBDE Framework Team

---

## Context

The DBDE Framework contains reusable runtime components (`framework/src/`) and feature-specific implementations (`databricks/notebooks/`, `databricks/pipelines/`). Without clear separation, feature code can drift into the framework, making upgrades and maintenance difficult.

---

## Decision

**Framework runtime (`framework/src/`) and feature code (`databricks/`) are strictly separated layers.**

### Layer Boundaries

| Layer | Directory | Purpose | Modifies framework? |
|---|---|---|---|
| **Framework Runtime** | `framework/src/` | Reusable, generic data engineering harness | — |
| **Feature Implementation** | `databricks/notebooks/`, `databricks/jobs/`, `databricks/pipelines/` | Domain-specific pipeline logic | No — imports framework |
| **Specification** | `openspec/` | SDD artifacts, contracts, designs | No |
| **Agent Configuration** | `.claude/`, `.cursor/`, `.kiro/`, etc. | IDE/agent instructions | No |

### Imports Flow

```
databricks/notebooks/01_ingest.py
  └─ from framework.src.config import FrameworkConfig     ✅ ALLOWED
  └─ from framework.src.pipeline import PipelineOrchestrator  ✅ ALLOWED

framework/src/pipeline.py
  └─ from framework.src.config import FrameworkConfig     ✅ ALLOWED (internal)
  └─ from databricks.notebooks import *                   ❌ FORBIDDEN (feature depends on framework, NOT vice versa)
```

---

## Rationale

| Concern | Without Separation | With Separation |
|---|---|---|
| Framework upgrades | Risk of breaking feature code | Framework versioned independently |
| Code review | Mixed concerns in same files | Clear intent per directory |
| Testing | Framework and feature tests coupled | Framework tests run independently |
| Onboarding | New engineers can't distinguish | Clear: framework = library, features = pipelines |
| DRY violations | Logic copy-pasted between features | Single source of truth in framework |

---

## Enforcement

1. `ruff` rules forbid circular imports from `databricks/` → `framework/`
2. CI check: `framework/src/` files must not import from `databricks/` or `openspec/`
3. Code review: "Does this belong in framework or in the feature?"
4. Framework source is pre-commit checked for zero dependencies on feature code

---

## Consequences

**Positive**:
- Framework can be packaged and versioned as a Python wheel
- Feature code is simpler — delegates to framework for cross-cutting concerns
- Easy to add new domains without touching framework

**Negative**:
- Requires discipline to keep separation clean
- Some patterns may feel verbose (importing framework in every notebook)

**Mitigations**:
- `%run ./framework/setup` provides a shared import block in Databricks notebooks
- `FrameworkConfig.from_widget()` standardizes boilerplate

---

## References

- `framework/src/__init__.py` — Public API surface
- `databricks/notebooks/01_ingest.py` — Example of clean separation
- [ADR-003](ADR-003-asset-bundles.md) — Deployment mechanism
