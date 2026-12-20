# Ticket Readiness Audit: `<scope>`

- **Audit Date**: YYYY-MM-DD
- **Source**: `<tracker export / ticket set>`
- **Overall Readiness**: `Ready` | `Ready with conditions` | `Not ready`
- **Blocking Condition (if Ready with conditions)**: `<exact condition and blocking ticket, or None>`

## Executive Summary

- Tickets reviewed: `<n>`
- Ready: `<n>`
- Ready with conditions: `<n>`
- Not ready: `<n>`
- Highest-risk issue: `<summary>`

## Findings

| Severity | Ticket / Field | Defect | Impact | Evidence | Exact Fix |
|---|---|---|---|---|---|
| High | `<TICKET-ID / field>` | `<defect>` | `<delivery or test impact>` | `<quoted text, missing field, or validator output>` | `<concrete edit>` |

## Readiness Checklist

Mark each item `[x]` only when verified from supplied evidence; leave `[ ]` and cite gaps otherwise.

- [ ] Outcome and beneficiary are explicit.
- [ ] Scope and explicit non-goals are defined.
- [ ] Every acceptance criterion is observable and independently verifiable.
- [ ] Happy, edge, failure, rollback, or migration cases are covered where relevant.
- [ ] Dependencies are complete, separated from hierarchy, and acyclic.
- [ ] Required owners, decisions, assets, environments, and open questions are identified.
- [ ] Estimate fits the agreed team capacity; unresolved unknowns have a time-boxed spike.
- [ ] Verification command or test evidence is named.
- [ ] Definition of Done is linked or applied consistently.
- [ ] No accepted decision or explicit non-goal is contradicted.

## Dependency & DAG Issues (`validate_dag.py`)

- Validator command & exit code: `<command and observed exit code, or Not applicable (single ticket)>`
- Cycles: `<cycle_nodes or None>`
- Unknown dependencies: `<gaps or None>`
- Won't-Do blockers: `<wont_do_blockers or None>`
- Sequencing breaches: `<sequencing_breaches or None>`
- Oversized or unestimated warnings: `<warnings or None>`

## Recommended Fixes

1. Exact ticket or field change (do not rewrite source tickets unless requested).
2. Missing evidence, decision, or owner (`[UNKNOWN]` / `[VERIFY]`).
3. Re-audit trigger.
