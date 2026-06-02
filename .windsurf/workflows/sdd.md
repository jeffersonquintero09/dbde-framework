---
title: SDD Workflow with Reflection Harness
description: Spec-Driven Development workflow for DBDE Framework — batched freeze + cross-model review
---

# SDD Workflow — Windsurf (Reflection Harness)

This workflow integrates the **Reflection Harness**: each planning artifact is reviewed by `@sdd-reflector` (DIFFERENT LLM) before freezing. Max 5 review rounds per batch.

> Based on [Reflection SDD — Peng Qian (2026)](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)

---

## Step 0: Explore
**Trigger**: Feature needs discussion before coding.

```
Output: openspec/changes/YYYYMMDD-<name>/explore-brief.md (half page)
Content: rejected alternatives, full mappings (no "e.g."), data flows, open issues
```

## Step 1: Propose + Reflect
**Trigger**: Exploration done.

```
1. Create proposal.md
2. ⬤ @sdd-reflector review (vs explore-brief.md) → fix 🔴 → ❄️ FREEZE
```
- [ ] Problem, scope, effort, acceptance criteria
- [ ] 🔴 Blocker issues fixed? (MAX 5 rounds)

## Step 2: Specs + Reflect
**Trigger**: Proposal frozen.

```
1. Create specs/<feature>.md
2. ⬤ @sdd-reflector review (vs frozen proposal) → fix 🔴 → ❄️ FREEZE
```
- [ ] RFC 2119 keywords, GIVEN/WHEN/THEN scenarios, data contracts
- [ ] 🔴 Blocker issues fixed?

## Step 3: Design + Reflect
**Trigger**: Specs frozen.

```
1. Create design.md with Mermaid diagram
2. ⬤ @sdd-reflector review (vs frozen proposal+specs) → fix 🔴 → ❄️ FREEZE
```
- [ ] Data flow, DDL, partitioning, PII masking, error handling
- [ ] 🔴 Blocker issues fixed?

## Step 4: Tasks + Reflect
**Trigger**: Design frozen.

```
1. Create tasks.md with traceability table
2. ⬤ @sdd-reflector review (vs all frozen) → fix 🔴 → DONE
```
- [ ] Tasks < 2h each, mapped to spec requirements
- [ ] 🔴 Blocker issues fixed?

## Step 5: Implement
**Trigger**: All artifacts passed reflection.

```
Action: Code per tasks.md. Use framework.src.* imports.
```
- [ ] No hardcoded credentials, audit columns on all tables, MLflow metrics

## Step 6: Test
- [ ] Unit tests pass (local PySpark), ruff check passes

## Step 7: Review + Archive
- [ ] All spec requirements met, naming conventions, review-log.md complete
- [ ] Move to openspec/changes/archived/, update system.md

---

## Reflection Harness Rules

| 🔴 Blocker | 🟡 Should Fix | 💡 Suggestion | MAX_ROUNDS | Frozen |
|---|---|---|---|---|
| Blocks freeze | Recommended | Optional | 5 per batch | Decision-level locked |
