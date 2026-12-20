# Tracking and Reporting Progress

## Evidence-Based Sources

- [Scrum Guide 2020](https://scrumguides.org/scrum-guide.html)
- [The 2025 Kanban Guide](https://kanbanguides.org/the-kanban-guide/)
- [DORA Core and research](https://dora.dev/research/)
- [Atlassian Scrum metrics](https://www.atlassian.com/agile/scrum/scrum-metrics)

## Normalize Before Reporting

Canonical statuses (aligned with `@scripts/validate_dag.py`):

| Canonical | Typical source states |
|---|---|
| `OPEN` | Open, Backlog, Todo, To Do, Proposed, Ready |
| `IN_PROGRESS` | In Progress, Doing, Started, In Review, Active |
| `BLOCKED` | Blocked, Waiting, Paused, Impeded |
| `DONE` | Done, Closed, Resolved, Complete, Completed, Merged, Shipped, Fixed |
| `WONT_DO` | Won't Do, Not Planned, Closed (Not Planned), Cancelled, Canceled |

Normalize status definitions per report. A merged PR is not automatically `DONE`;
completion requires the ticket's acceptance criteria and release constraints.
Flag missing or unrecognized source statuses explicitly rather than silently
assuming they passed or are ready.

## Three-Way Reconciliation

Compare:

1. Tracker status and evidence.
2. Branch/commit/PR state.
3. Code, tests, configuration, and deployed behavior.

Record discrepancies with exact codes:

- `PREMATURE_CLOSURE`: tracker `DONE` without merged or verified evidence.
- `STALE_TRACKER`: verified code/test evidence exists, but tracker remains open.
- `PHANTOM_COMPLETION`: code exists, but acceptance criteria are unwired, stubbed, or untested.
- `SCOPE_CREEP`: code or issue work has no approved ticket or requirement provenance.
- `ORPHANED_BRANCH`: branch/PR has no owning ticket.

## Criterion Evidence Verification

Verify every acceptance criterion individually in a 1:1 matrix and assign exactly one label:

| Label | Meaning | Required Proof |
|---|---|---|
| `VISIBLE` | Criterion is implemented, wired into active execution paths, and verified by passing automated test or deterministic check | Cite `file:line` for both implementation caller/wiring and test/verification command |
| `PARTIAL` | Implementation exists in part, or behavior works only for the happy path while edge cases, wiring, or tests remain incomplete | Cite observed `file:line` plus exact missing edge case, caller, or test gap |
| `NOT_VISIBLE` | No supporting implementation found in the supplied codebase/artifacts, or only stubbed/unwired dead code exists | Cite searched paths/symbols and mark as missing or unwired |
| `EXTERNAL` | Fulfillment depends on an external system, runtime deployment, SaaS setting, or manual sign-off not present in the supplied files | Cite external evidence link (dashboard, run log, ticket approval) or mark `[VERIFY]` |

Never mark stubbed or dead code (functions/routes defined but never registered or invoked) as `VISIBLE`; classify it as `PARTIAL` or `NOT_VISIBLE` and record a `PHANTOM_COMPLETION` discrepancy if the ticket claims `DONE`.

## Progress Metrics

Report both counts and value-weighted scope. Prefer:

- Tickets and points done/total, explicitly labeling points as team-relative estimates (and reporting unestimated tickets separately rather than inventing point values).
- Milestone exit criteria met/total.
- Blocked work, blocked duration, and missing dependency owner.
- Ready frontier, in-progress count, critical-path points, and sequencing breaches from `@scripts/validate_dag.py`.
- Lead time and cycle time distributions for a stable workflow.
- RAID: risks, assumptions, issues, and dependencies with named owners and due dates (`[UNKNOWN]` when unstated).

Avoid turning velocity, cycle time, or throughput into individual performance
scores. Avoid averages when outliers dominate; show median and sample count.

## Status Report

For stakeholders, lead with:

1. Overall health and outcome.
2. Completed outcomes and verified evidence.
3. Upcoming work, ready frontier, and decision points.
4. Blockers, risks, assumptions, dependencies, and reconciliation discrepancies.
5. Requested decisions with owners and due dates (`[UNKNOWN]` when missing).
