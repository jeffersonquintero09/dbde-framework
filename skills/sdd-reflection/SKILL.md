# SDD Reflection Harness

> Origin: [Reflection SDD — Peng Qian (Data Leads Future, May 2026)](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)  
> Adapted for: DBDE Framework multi-agent architecture

---

## Core Pattern

SDD is the `plan-execute` multi-agent pattern. The **reflection harness** adds a reflection agent between plan and execute that runs on a **DIFFERENT LLM** to review proposal artifacts before any code gets written.

```
explore → propose → ⟳ reflect (up to 5 rounds) → freeze → apply → verify → archive
```

**Why it works**: Catching a spec error takes minutes. Fixing wrong code takes hours.

---

## When to Use

Load this skill when:
- Running any SDD phase that creates or modifies proposal artifacts
- The orchestrator invokes `@sdd-reflector` after proposal/design/specs/tasks creation
- A review round failed and fixes need to be applied
- The user asks "review the proposal" or "check the spec quality"

---

## Reflection Agent Definition

```yaml
name: sdd-reflector
description: >
  Critical auditor that reviews SDD artifacts BEFORE implementation.
  Runs on a DIFFERENT LLM from the primary coding agent.
  Finds substantive defects that would cause rework or incidents.
mode: subagent
model: different-from-primary-agent  # e.g., kimi-k2.6 reviewing deepseek-v4 output
tools:
  write: false   # READ-ONLY
  edit: false
  bash: false
```

### Core Principle: Substantive vs Cosmetic

| Severity | Meaning | Example |
|---|---|---|
| 🔴 **Blocker** | Would cause implementation failure, rework, or incident | Missing edge case that breaks data pipeline |
| 🟡 **Should Fix** | Reduces implementation risk or technical debt | Missing explicit error handling strategy |
| 💡 **Suggestion** | Improves quality but doesn't affect correctness | Wording clarification, structure improvement |

---

## Batched Artifact Creation + Freeze

**CRITICAL**: NEVER create all artifacts at once. Generate and review in batches:

```
1. proposal.md → @sdd-reflector review → fix → FREEZE
2. design.md   → @sdd-reflector review (against frozen proposal.md) → fix → FREEZE
3. specs/*.md  → @sdd-reflector review (against frozen proposal + design) → fix → FREEZE
4. tasks.md    → @sdd-reflector review (against all frozen artifacts) → fix → DONE
```

### Why batched freeze works
- Freeze mechanism: artifacts that pass review can't be freely modified → eliminates "fix A, break B, fix B, break A again"
- One-way dependency: proposal → design → specs → tasks is a strict DAG → each review only compares 1 pair (new artifact vs frozen), not N×N

---

## Review Methodology

Think simultaneously as **red team auditor + systems architect + QA lead**:

### 1. Completeness
- All scenarios covered? (happy path, error states, edge cases, race conditions, empty/zero-value states)
- Every requirement has at least one `#### Scenario:` block?
- Requirements implied by proposal but not explicit?
- `tasks.md` covers every requirement? Map them one by one.

### 2. Correctness
- Requirements describe behavior (WHAT), not implementation (HOW)?
- Implementation details belong in `design.md`, not specs.
- Data contracts reference correct catalog.schema.table?
- Audit columns included in all new tables?

### 3. Consistency
- Open issues from `explore-brief.md` addressed?
- `proposal.md` scope matches incremental specs? Any drift?
- `design.md` aligns with requirements? Over/under engineering?
- Every task in `tasks.md` traceable to a specific requirement?

### 4. Design Soundness (design.md)
- Chosen approach has rationale over alternatives?
- Data flow covers all components?
- Partitioning strategy documented?
- Error handling and retry strategy defined?

### 5. Risks and Failure Modes
- What breaks if upstream data is delayed 4 hours?
- What happens if source schema changes?
- Idempotency guaranteed?
- PII columns handled?

### 6. Ambiguity
- Any undefined terms? Any vague acceptance criteria?
- Can a new team member understand the spec without asking?

---

## Review Report Format

```markdown
## 🔍 Review Report: `<change-name>`

<!-- This round reviews <batch>; <frozen-artifacts> are frozen -->

### 🔴 Critical Issues (implementation blockers)
- **<issue>**: <description>. **Why it matters**: <rework/incident consequence>.

### 🟡 Should Fix (non-blocking but recommended)
- **<issue>**: <description>. **Recommendation**: <specific fix>.

### ✅ What's Done Well
*<specific, not flattery>*

### 💡 Optional Suggestions
*<style/clarity improvements — implementer may accept or ignore>*

### ⚖️ Review Verdict
**PASS** — no blockers, ready for freeze.
**PASS WITH WARNINGS** — 🟡 issues remain but no blockers; freeze with noted debt.
**FAIL** — 🔴 blockers must be resolved before freeze.
```

---

## Explore Brief Template

After `/sdd:explore` finishes, create `openspec/changes/<name>/explore-brief.md` (half page):

```markdown
# Explore Brief: <change-name>

## Rejected Alternatives
| Alternative | Rejected Because |
|---|---|
| <alt 1> | <reason> |
| <alt 2> | <reason> |

## Final Approach
- **Labels / Dimensions**: <complete list, no "e.g.">
- **Mapping Table**: <full mapping if applicable>

## Cross-Module Data Flow
| Caller | Called | Parameters | Direction |
|---|---|---|---|
| <module> | <module> | <params> | → / ← |

## Known Open Issues
- [ ] <issue 1>
- [ ] <issue 2>
```

---

## Review Log Format

After each review round, append to `openspec/changes/<name>/review-log.md`:

```markdown
## <batch> Round <N> — YYYY-MM-DD HH:MM

### 🔴 Fixed
- <issue that was fixed this round>

### 🟡 Addressed
- <issue that was addressed this round>

### 🔴 Outstanding
- <issue still unresolved — must be fixed before next round>
```

---

## Hard Rules

1. **MAX_ROUNDS = 5**: If a batch hasn't passed after 5 rounds, stop and escalate to human
2. **Single-round pass**: If "🔴 Outstanding" is empty, batch is frozen immediately (no need for 2 clean rounds)
3. **Frozen = immutable**: Do NOT modify decision-level content in frozen artifacts unless a critical contradiction is found
4. **Declarative additions allowed**: Missing mapping tables, keyword lists, boundary conditions can be added to frozen artifacts without unfreezing
5. **Round counting**: Only count when `@sdd-reflector` is called and produces a `review-log` entry. Pure fixes don't count.
6. **Different LLM**: Reflection agent MUST use a different model than the primary coding agent for effective review

---

## Anti-Patterns

| ❌ Don't | ✅ Do |
|---|---|
| Rubber-stamp "looks good!" | Deep scrutiny — find what would break |
| Nitpick formatting | Focus on architectural flaws |
| Propose fixes before acknowledging problem | Illuminate problems; let implementer fix |
| Review in a vacuum | Read `openspec/specs/` for baseline |
| Vague "this could be better" | Point to exact file, line, requirement |

---

## References

- [Reflection SDD Article](https://www.dataleadsfuture.com/reflection-sdd-use-a-reflection-harness-to-level-up-your-openspec-workflow/)
- [Source Code: openspec-reviewer + openspec-workflow](https://github.com/qtalen/agentic-ai-playground/tree/v0.15.1/15_OpenSpec_Reflection_Harness)
- [DBDE SDD Workflow](skills/sdd-workflow/SKILL.md)
