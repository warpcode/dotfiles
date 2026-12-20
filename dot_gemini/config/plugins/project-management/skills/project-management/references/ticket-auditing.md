# Technical Ticket Auditing

## Audit Dimensions

| Dimension | Fail if |
|---|---|
| Outcome | Value, user, or system effect is unclear |
| Scope | In/out boundaries are missing or contradictory |
| Acceptance | Criteria are vague, untestable, partial, or absent |
| Readiness | Blocking questions or missing prerequisites remain |
| Dependencies | Execution order is encoded as parent/child scope only |
| Slicing | Item is horizontal, oversized, or bundles unrelated outcomes |
| Risk | Material risks, mitigations, rollback, or migration needs are missing |
| Traceability | Goal, parent, evidence, or design decision is not linked |
| Definition of Done | Quality, testing, docs, observability, and release checks vary by ticket |
| Ground truth | Status is trusted without ticket/code/branch/PR evidence |

## Findings Format

For each finding:

```markdown
- **[HIGH/MEDIUM/LOW]** `TICKET-ID / FIELD`
  - Defect:
  - Impact:
  - Evidence:
  - Exact fix:
```

Severity guidance:

- **High**: blocks delivery, contradicts an accepted decision, lacks pass/fail
  completion, or creates a dependency cycle.
- **Medium**: causes predictable rework, ambiguous testing, or unclear
  ownership/sequence.
- **Low**: improves consistency or traceability without immediate delivery risk.

## Ready-to-Start Checklist

- [ ] Outcome and beneficiary are explicit.
- [ ] Scope and non-goals are explicit.
- [ ] Every criterion is observable and independently verifiable.
- [ ] Happy, edge, failure, rollback, or migration cases are covered where relevant.
- [ ] Dependencies are named and current.
- [ ] Required owners, decisions, assets, environments, or approvals are identified.
- [ ] Estimate is within team capacity; uncertainty has a spike or other exit.
- [ ] Verification command or test evidence is named.
- [ ] Definition of Done is linked or applied.
- [ ] No accepted decision or non-goal is contradicted.

## Audit Result

Use `Ready`, `Ready with conditions`, or `Not ready`.
For `Ready with conditions`, name the exact condition and blocking ticket.
