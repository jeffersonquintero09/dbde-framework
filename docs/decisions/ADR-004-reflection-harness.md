# ADR-004: Reflection Harness in SDD Workflow

**Status**: Accepted  
**Date**: 2026-06-02  
**Author**: DBDE Framework Team  
**Source**: [Reflection SDD — Peng Qian (Data Leads Future, May 2026)](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)  
**Source code**: [qtalen/agentic-ai-playground — 15_OpenSpec_Reflection_Harness](https://github.com/qtalen/agentic-ai-playground/tree/v0.15.1/15_OpenSpec_Reflection_Harness)

---

## Context

The DBDE Framework uses Spec-Driven Development (SDD) — a `plan-execute` multi-agent pattern where artifacts (proposal, specs, design, tasks) are created by an AI agent and then implemented. However, even with SDD, models produce hidden bugs, miss edge cases, and create inconsistencies between artifacts — defects that propagate to the implementation.

The alternative was to rely solely on the primary agent to self-review its output, which is inherently limited: an LLM reviewing its own work has the same blind spots.

---

## Decision

We introduce a **Reflection Harness** into the SDD workflow — a dedicated reflector agent (`@sdd-reflector`) that runs on a **different LLM** from the primary coding agent. The reflector reviews each planning artifact before it is frozen and before any code is written.

### Key mechanisms

1. **Batched Creation + Freeze**: Artifacts are created one at a time (proposal → design → specs → tasks), reviewed by the reflector, and frozen before the next batch begins
2. **Cross-model review**: The reflector uses a different model — e.g., Kimi K2.6 reviewing DeepSeek V4 output — enabling detection of blind spots
3. **Severity classification**: 🔴 Blocker (blocks freeze), 🟡 Should Fix (recommended), 💡 Suggestion (optional)
4. **Hard cap**: MAX_ROUNDS = 5 per batch — escalate to human if still failing
5. **Persistent audit trail**: `explore-brief.md` captures explore requirements; `review-log.md` logs each round

---

## Rationale

| Factor | Self-review only | Reflection Harness |
|---|---|---|
| Blind spots | Same model = same weaknesses | Different model = different perspective |
| Artifact consistency | N×N drift across files | Batched freeze = 1 pair per review |
| Explore context loss | Lost after session compaction | `explore-brief.md` persists |
| Audit trail | None | `review-log.md` per batch per round |
| Escalation | Manual guesswork | Hard cap at 5 rounds + human handoff |

**Proven impact**: DeepSeek V4 Pro + Reflection Harness produces code quality matching Claude Opus 4.6 at a fraction of the cost.

---

## Consequences

**Positive**:
- Defects caught in planning phase — hours saved vs fixing wrong code
- Cross-model review detects architectural flaws the primary agent missed
- Explore requirements persist across sessions via `explore-brief.md`
- Full audit trail for every decision change via `review-log.md`
- Escalation path prevents infinite review loops

**Negative**:
- Longer planning phase (extra review rounds + token cost)
- Requires availability of multiple LLMs for effective cross-model review
- Frozen artifacts restrict flexibility — unfreezing requires restarting all subsequent batches

**Mitigations**:
- MAX_ROUNDS = 5 prevents runaway token consumption
- Single-round pass avoids unnecessary review cycles
- Declarative additions (mappings, scenarios, boundary conditions) allowed without unfreezing
- Bug fixes explicitly exempt from the proposal workflow (existing rule)

---

## Implementation

| Component | Location |
|---|---|
| Reflection skill | `skills/sdd-reflection/SKILL.md` |
| Workflow skill | `skills/sdd-workflow/SKILL.md` |
| Cursor reflector | `.cursor/agents/sdd-reflector.md` |
| Claude reflector | `.claude/agents/sdd-reflector.md` |
| Kiro reflector | `.kiro/agents/sdd-reflector.md` |
| Kimi reflector | `.kimi/agents/sdd-reflector.md` |
| Gemini reflector | `.gemini/agents/sdd-reflector.md` |
| Architecture doc | `docs/architecture.md` |
| Implementation guide | `docs/IMPLEMENTATION-GUIDE.md` |

---

## References

- [Reflection SDD Article](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)
- [OpenSpec Reflection Harness Source](https://github.com/qtalen/agentic-ai-playground/tree/v0.15.1/15_OpenSpec_Reflection_Harness)
- [OpenSpec SDD Workflow](https://github.com/Fission-AI/OpenSpec)
- [DBDE Architecture](docs/architecture.md)
