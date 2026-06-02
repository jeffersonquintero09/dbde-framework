# SDD Workflow — DBDE Framework

> Mandatory prerequisite for ALL SDD operations.  
> Origin: Adapted from OpenSpec workflow + Reflection Harness (Peng Qian, 2026)  
> Applied to: DBDE Framework multi-agent architecture

---

## SDD Workflow (Mandatory)

**Every code change needs a proposal first. Code comes after.**

### The Full Flow

```
explore → explore-brief → propose → reflect → design → reflect → specs → reflect → tasks → reflect → apply → verify → archive
                                                                                                    ↑_______________↓
                                                                                                    (re-apply on FAIL)
```

### Phase Table

| Phase | Agent | Input | Output | Frozen After |
|---|---|---|---|---|
| `sdd-explore` | Primary | User request | Discussion + `explore-brief.md` | — |
| `sdd-propose` | Primary | explore-brief.md | `proposal.md` | ✅ (after reflect) |
| `sdd-spec` | Primary | Frozen proposal | `specs/*.md` | ✅ (after reflect) |
| `sdd-design` | Primary | Frozen proposal + spec | `design.md` | ✅ (after reflect) |
| `sdd-tasks` | Primary | All frozen artifacts | `tasks.md` | ✅ (after reflect) |
| `sdd-reflect` | **Reflector (different LLM)** | Current batch + frozen artifacts + explore-brief.md | Review report + `review-log.md` | — |
| `sdd-apply` | Primary | `tasks.md` + frozen specs | Code changes + `apply-progress` | — |
| `sdd-verify` | Primary | Code + specs + tasks | `verify-report` | — |
| `sdd-archive` | Primary | All artifacts | `archive-report` | ✅ |

---

## Hard Rules

- **No proposal, no code**: If the user asks to modify code, confirm a matching proposal exists first, or create one.
- **No proposal, no edits**: Before editing any file, check a matching change directory exists under `openspec/changes/`.
- **No coding in Explore mode**: Discuss only — no proposals, no edits, no tests.
- **Bug fixes are exempt**: Bug fixes don't require creating or editing a proposal.
- **After a change is done**: Run `sdd-verify` to check implementation matches the proposal.

---

## Batched Creation + Reflection Harness

### The Reflection Loop

```
1. Create ONE batch artifact (proposal.md / design.md / specs/ / tasks.md)
2. Call @sdd-reflector to review (against frozen artifacts + explore-brief.md)
3. If 🔴 issues found → fix current batch → go to 2 (next review round)
4. If no 🔴 issues → freeze current batch → move to next batch
5. MAX_ROUNDS = 5: If still failing, escalate to human
```

### Batch Order (STRICT)

```
2a. proposal.md  → reflect → fix → FREEZE proposal
2b. design.md    → reflect → fix (against frozen proposal) → FREEZE design
2c. specs/*.md   → reflect → fix (against frozen proposal + design) → FREEZE specs
2d. tasks.md     → reflect → fix (against all frozen) → DONE
```

### Freeze/Unfreeze Rules
- Frozen artifacts: **do NOT modify decision-level content**
- Declarative additions (mapping tables, boundary conditions, scenarios) → allowed without unfreezing
- Critical contradiction found in frozen artifact → unfreeze it AND all artifacts after it → re-review from there

---

## Explore Phase Requirements

After explore, create `openspec/changes/<name>/explore-brief.md` (half-page):

- **Rejected alternatives** and why
- **Full labels/dimensions/mapping tables** (complete — no "e.g.")
- **Cross-module data flows** (who calls who, what params)
- **Known open issues**

The explore-brief serves as the **completeness checklist** for proposal and design reviews.

---

## Review Log

After each reflect round, append to `openspec/changes/<name>/review-log.md`:

```markdown
## <batch> Round <N> — YYYY-MM-DD HH:MM
### 🔴 Fixed
- <issue>
### 🟡 Addressed
- <issue>
### 🔴 Outstanding
- <issue>
```

---

## Result Contract

Every phase returns:
```json
{
  "status": "done | blocked | partial",
  "executive_summary": "one-line result",
  "artifacts": ["files or topic_keys written"],
  "next_recommended": "next phase",
  "risks": "issues or open questions",
  "skill_resolution": "paths-injected | none"
}
```
