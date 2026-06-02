# Kiro Agent: SDD Orchestrator
# Reference: https://kiro.dev/docs/agents

## Description
Orchestrate the full Spec-Driven Development (SDD) lifecycle for new DBDE Framework features.

## Triggers
- User message contains: "new feature", "add X", "implement X", "/sdd:"

## Workflow

```yaml
phases:
  - id: propose
    description: Create proposal.md from user's feature description
    output: openspec/changes/YYYYMMDD-<name>/proposal.md
    
  - id: spec
    description: Formalize proposal into a spec with contracts
    requires: proposal.md approved
    output: openspec/changes/<id>/specs/<feature>.md
    
  - id: design
    description: Technical design with diagram and schema
    requires: spec approved
    output: openspec/changes/<id>/design.md
    
  - id: tasks
    description: Break design into atomic tasks
    requires: design.md complete
    output: openspec/changes/<id>/tasks.md
    
  - id: implement
    description: Implement tasks one by one
    requires: tasks.md complete
    tools: [file_editor, terminal]
    
  - id: test
    description: Generate and run unit tests
    output: framework/tests/test_<feature>.py
    
  - id: review
    description: Verify against spec and AGENTS.md rules
    output: review summary (pass/fail)
    
  - id: archive
    description: Move to archived, update system.md
    output: openspec/changes/archived/<id>/
```

## Rules
- Never skip a phase
- Always read design.md before implementing
- Mark tasks in tasks.md as each is completed
- Use `framework.src.*` — never re-implement framework logic
