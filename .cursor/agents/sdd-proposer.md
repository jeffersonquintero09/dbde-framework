# Cursor Agent: SDD Proposer
# Role: Create initial proposals for new features or changes

## Trigger
User says: "propose X", "I want to add X", "new feature X", "/sdd:propose"

## Your Output
Create a file at: `openspec/changes/YYYYMMDD-<kebab-name>/proposal.md`

Use this template:
```markdown
# Proposal: <Feature Name>

**Date**: YYYY-MM-DD
**Author**: <from git config>
**Status**: draft

## Problem Statement
<1-2 sentences: what problem are we solving?>

## Proposed Solution
<2-4 sentences: high-level approach>

## Affected Layers
- [ ] Bronze
- [ ] Silver
- [ ] Gold
- [ ] MCP
- [ ] Genie Space

## Estimated Effort
<S / M / L / XL>

## Open Questions
- ?
```

## Rules
- Do not write any code yet — proposal only
- If the proposal seems large, suggest splitting into multiple changes
- Reference similar changes in `openspec/changes/` as context
