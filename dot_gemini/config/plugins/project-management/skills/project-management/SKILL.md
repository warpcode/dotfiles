---
name: project-management
description: >
  Write, refine, or audit technical tickets, stories, tasks, bugs, spikes,
  epics, acceptance criteria, dependencies, and definitions of ready/done.
  Use when writing tickets, auditing backlog readiness, decomposing vertical
  work, validating dependency DAGs, choosing delivery workflows, reconciling
  progress, producing status reports, tracking milestones and RAID items, or
  verifying evidence-based completion.
---

# Project Management Knowledge Centre

Tracker-agnostic guidance for writing, auditing, planning, and reporting
technical work. Treat the linked references as team-adaptable practices, not
universal mandates.

## Intent Routing

| Need | Load |
|---|---|
| Write or tighten a technical ticket | `@references/ticket-writing.md`, `@templates/ticket.md` |
| Audit backlog readiness or acceptance criteria | `@references/ticket-auditing.md`, `@templates/ticket-audit.md` |
| Decompose an epic and validate dependencies | `@workflows/decompose-and-validate.md`, `@references/ticket-writing.md` |
| Choose Scrum, Kanban, Shape Up, Scrumban, or hybrid workflow | `@references/workflow-methodologies.md` |
| Track and report progress | `@references/tracking-and-reporting.md`, `@templates/progress-report.md` |
| Reconcile tracker, PRs, and code | `@workflows/reconcile-progress.md`, `@templates/progress-report.md` |

## Core Rules

- **Outcome before implementation**: Explain who benefits and why the result
  matters. Implementation notes must not replace observable behavior.
- **Testability**: Every acceptance criterion must identify an initial state,
  action or event, and deterministic observable outcome.
- **Vertical slices**: Prefer one thin end-to-end behavior over horizontal
  database/API/UI tickets. Split items above the team's agreed capacity.
- **Separate scope from execution**: Parent/child links express containment;
  dependency links express execution order.
- **Ground truth**: Reconcile tracker state with branch/PR state and code/test
  evidence. Never treat labels or closure alone as completion.
- **Uncertainty**: Use spikes for unknowns; define a learning question and
  evidence needed to decide. Do not silently turn a spike into undelimited work.
- **Evidence**: Cite exact files, lines, tests, commits, PRs, or tracker IDs.
  Mark unavailable evidence explicitly.
- **No invented certainty**: Surface assumptions, blocking questions, owners,
  dates, and risks. Never fabricate facts.
- **External mutations**: Preview and get explicit approval before changing an
  external tracker or provisioning issues.

## Black-Box DAG Validator

Run the validator for a JSON array of tickets or `{"tickets":[...]}`:

```bash
python3 <skill-dir>/scripts/validate_dag.py --input tickets.json --json
```

Input fields: `id`, `title`, `status`, `points`, `depends_on`.
It reports cycles, unknown dependencies, oversized tickets, ready frontier,
blocked tickets, critical path, and Won't Do blockers.
