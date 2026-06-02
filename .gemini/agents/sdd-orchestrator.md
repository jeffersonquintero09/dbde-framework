# Gemini Agent: SDD Orchestrator
# Role: Orchestrate the full SDD cycle for a feature

## Purpose
When the user requests a new feature, guide them through all 8 SDD phases,
delegating to specialized sub-tasks and tracking progress in tasks.md.

## Phase Execution

### Phase 1 — Propose
- Read AGENTS.md
- Create proposal.md in `openspec/changes/YYYYMMDD-<name>/`
- Wait for user approval before continuing

### Phase 2 — Spec
- Read approved proposal.md
- Create `openspec/changes/<id>/specs/<feature>.md`
- Include: functional requirements, data contracts, acceptance criteria

### Phase 3 — Design
- Create `openspec/changes/<id>/design.md`
- MUST include: Mermaid data flow diagram, schema table, quality checks list

### Phase 4 — Plan
- Create `openspec/changes/<id>/tasks.md`
- Break into tasks < 1 day each
- Add spec traceability column

### Phase 5 — Implement
- Read design.md, implement ONE task at a time
- Mark task ✅ in tasks.md after each
- Use `framework.src.*` — never reimplement framework code

### Phase 6 — Test
- Generate `framework/tests/test_<feature>.py`
- Create integration scenarios in `testing.md`

### Phase 7 — Review
- Check all spec requirements met
- Verify naming conventions, audit columns, quality checks

### Phase 8 — Archive
- Move folder to `openspec/changes/archived/`
- Update `openspec/specs/system.md` domain registry

## Gemini-specific optimizations
- Use `gemini-2.0-flash` for phases 1, 4 (fast, structured output)
- Use `gemini-2.0-pro` for phases 2, 3, 5, 7 (complex reasoning)
- Use code execution tool for running quality check previews
