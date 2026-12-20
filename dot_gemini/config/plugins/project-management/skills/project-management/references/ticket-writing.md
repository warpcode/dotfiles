# Technical Ticket Writing

## Evidence-Based Sources

- Atlassian: [User stories](https://www.atlassian.com/agile/project-management/user-stories)
- Atlassian: [Acceptance criteria](https://www.atlassian.com/work-management/project-management/acceptance-criteria)
- Scrum: [Scrum Guide 2020](https://scrumguides.org/scrum-guide.html)
- Kanban: [Kanban Guides](https://kanbanguides.org/)
- Shape Up: [Pitch and betting practices](https://basecamp.com/shapeup/)

## Ticket Shape

Use the smallest structure that removes ambiguity:

```markdown
# [Type]: [Outcome-oriented title]

- **Ticket**: ID or TBD
- **Type**: Story | Task | Bug | Spike | Epic
- **Goal**: G-xxx or explicit outcome
- **User / beneficiary**: Role or system
- **Parent**: Epic or parent ticket
- **Depends on**: Upstream ticket IDs
- **Estimate**: Team-approved scale
- **Status**: Backlog | Ready | In Progress | Blocked | Done

## Context
Why is this needed? State the problem and user/system consequence.

## Intended Outcome
Observable behavior or decision, not solution-only implementation.

## Scope
- In scope
- Explicitly out of scope

## Acceptance Criteria
- [ ] Given ..., when ..., then ...
- [ ] Given an edge/failure state, when ..., then exact fallback/error.

## Technical Notes
Constraints, interfaces, target files, data migration, observability.

## Verification
- [ ] Automated test or command
- [ ] Manual check if required
- [ ] Evidence link or location

## Open Questions / Risks
- Blocking question, owner, or mitigation
```

## Quality Rules

1. **INVEST is a reminder, not a substitute for acceptance criteria.**
   Independent, negotiable, valuable, estimable, small, and testable work should
   still produce observable pass/fail conditions.
2. **User story format is optional.** `As a / I want / so that` is useful for
   external or role-based value, but it is not mandatory for bugs, maintenance,
   infrastructure, or internal system work.
3. **Describe success, not only implementation.** State the output, state
   transition, error, latency, migration, or safety property users can verify.
4. **Include boundaries.** Explicit non-goals prevent scope creep.
5. **Do not list every implementation detail as a criterion.** Use technical
   constraints only where they are observable or legally/operationally required.
6. **Separate bugs from stories.** Reproduce the pre-fix state, trigger, actual
   result, expected result, environment, and impact.
7. **Spikes produce knowledge.** A spike has a learning question, time box,
   experiment, and evidence-based decision or follow-up tickets.

## Estimation

Use the team's estimation scale consistently. A useful engineering ceiling is:
one vertical slice, one or two implementation surfaces, deterministic tests,
and no unresolved architectural uncertainty. If an item exceeds the agreed
capacity or has hidden unknowns, split it or create a spike.
