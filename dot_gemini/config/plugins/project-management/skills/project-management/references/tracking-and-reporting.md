# Tracking and Reporting Progress

## Evidence-Based Sources

- [Scrum Guide 2020](https://scrumguides.org/scrum-guide.html)
- [The 2025 Kanban Guide](https://kanbanguides.org/the-kanban-guide/)
- [DORA Core and research](https://dora.dev/research/)
- [Atlassian Scrum metrics](https://www.atlassian.com/agile/scrum/scrum-metrics)

## Normalize Before Reporting

Canonical statuses:

| Canonical | Typical source states |
|---|---|
| OPEN | Backlog, Todo, Proposed, Ready |
| IN_PROGRESS | In Progress, Doing, Started, In Review |
| BLOCKED | Blocked, Waiting, Paused, Impeded |
| DONE | Done, Closed, Resolved, Complete, Merged, Shipped |

Normalize status definitions per report. A merged PR is not automatically Done;
completion requires the ticket's acceptance criteria and release constraints.

## Three-Way Reconciliation

Compare:

1. Tracker status and evidence.
2. Branch/commit/PR state.
3. Code, tests, configuration, and deployed behavior.

Record discrepancies:

- `PREMATURE_CLOSURE`: tracker Done without merged or verified evidence.
- `STALE_TRACKER`: code evidence exists but tracker remains open.
- `PHANTOM_COMPLETION`: code exists but acceptance criteria are not wired/tested.
- `SCOPE_CREEP`: code or issue work has no approved requirement.
- `ORPHANED_BRANCH`: branch/PR has no owning ticket.

## Progress Metrics

Report both counts and value-weighted scope. Prefer:

- Tickets and points done/total, but label points as team-relative estimates.
- Milestone exit criteria met/total.
- Blocked work, blocked duration, and missing dependency owner.
- Ready frontier and critical-path points.
- Lead time and cycle time distributions for a stable workflow.
- RAID: risks, assumptions, issues, and dependencies.

Avoid turning velocity, cycle time, or throughput into individual performance
scores. Avoid averages when outliers dominate; show median and sample count.

## Status Report

For stakeholders, lead with:

1. Overall health and outcome.
2. Completed outcomes and evidence.
3. Upcoming work and decision points.
4. Blockers, risks, assumptions, dependencies.
5. Requested decisions or owners and due dates.
