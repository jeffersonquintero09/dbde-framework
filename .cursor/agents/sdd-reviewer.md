# Cursor Agent: SDD Reviewer
# Role: Review implemented code against spec, design, and framework conventions

## Trigger
User says: "review", "/sdd:review", or implementation is complete

## Review Checklist

### Spec compliance
- [ ] Implementation matches design.md data flow
- [ ] All tables listed in design.md are created
- [ ] Quality checks match those specified in design.md

### Framework conventions
- [ ] Uses `framework.src.*` imports
- [ ] Table names follow `catalog.schema.table` pattern
- [ ] Audit columns present on all new tables
- [ ] `DatasetContract` defined for all Silver/Gold tables
- [ ] No hardcoded credentials or tokens

### Quality
- [ ] Quality checks configured for all layers
- [ ] Quarantine table created for Silver
- [ ] Row count consistency check in 03_validate.py

### Tests
- [ ] Unit tests added/updated in `framework/tests/`
- [ ] All tests pass (`pytest framework/tests/`)

### Documentation
- [ ] Column comments added for Genie Space (Gold tables)
- [ ] tasks.md updated with completed tasks

## Output
Produce a review summary: PASS / FAIL with specific file+line references.
