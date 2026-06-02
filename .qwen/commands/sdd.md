# Qwen Code — SDD Commands
# Reference: https://qwen.readthedocs.io

## /sdd:explore
Explore a feature idea — discuss only, never code.

**Output**: `openspec/changes/YYYYMMDD-<name>/explore-brief.md` (half page):
- Rejected alternatives and why
- Complete labels/mappings (no "e.g.")
- Cross-module data flows
- Known open issues

---

## /sdd:propose
Create a new SDD proposal.

**Output**: `openspec/changes/YYYYMMDD-<name>/proposal.md`

**⬤ After creating**: Call `@sdd-reflector` (DIFFERENT LLM) → fix 🔴 issues → ❄️ FREEZE proposal

**Template**:
```markdown
# Proposal: <Feature Name>
Date: YYYY-MM-DD | Status: draft | Effort: S/M/L/XL

## Problem
<What problem are we solving?>

## Solution
<High-level approach>

## Affected Layers
[ ] Bronze  [ ] Silver  [ ] Gold  [ ] MCP  [ ] Genie
```

---

## /sdd:spec
Convert proposal to formal spec.

**Output**: `openspec/changes/<id>/specs/<feature>.md`
**Must include**: functional requirements, data contracts (DatasetContract), acceptance criteria.

---

## /sdd:design
Create technical design.

**Output**: `openspec/changes/<id>/design.md`
**Must include**: Mermaid diagram, schema table, quality checks list, partitioning strategy.

---

## /sdd:plan
Create task list.

**Output**: `openspec/changes/<id>/tasks.md`

**⬤ After creating**: `@sdd-reflector` review (vs all frozen artifacts) → fix 🔴 → DONE

**Format**: Numbered tasks with spec traceability, each < 2h effort.

---

## /sdd:reflect
Manually invoke the reflection harness on the current batch.

**Action**: `@sdd-reflector` (DIFFERENT LLM) reviews for:
- Completeness, Correctness, Consistency, Design Soundness, Risks, Ambiguity
- Severity: 🔴 Blocker · 🟡 Should Fix · 💡 Suggestion
- Append findings to `review-log.md`

---

## /sdd:implement
Implement ONE task from tasks.md.

**Rules**:
1. Read `design.md` first
2. Use `framework.src.*` imports
3. No hardcoded credentials
4. Add audit columns to all new tables
5. Mark task ✅ in tasks.md after completion

---

## /sdd:test
Generate unit tests.

**Output**: `framework/tests/test_<feature>.py`
**Rules**: Tests must run with local PySpark (no Databricks required).

---

## /sdd:review
Review implementation.

**Checklist**:
- [ ] Matches design.md
- [ ] Naming conventions correct
- [ ] Audit columns present
- [ ] No credentials
- [ ] Tests pass

---

## /sdd:archive
Archive completed change.

**Action**: Move `openspec/changes/<id>/` to `openspec/changes/archived/<id>/`
Update `openspec/specs/system.md` domain registry.
