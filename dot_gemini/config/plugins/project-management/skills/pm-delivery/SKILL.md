---
name: pm-delivery
description: >
  Write, refine, or audit technical tickets, stories, tasks, bugs, spikes,
  epics, acceptance criteria, dependencies, and definitions of ready/done.
  Use when asked to "write a ticket", "audit this backlog", "check ticket
  readiness", "decompose an epic", "validate a dependency DAG", compare "Scrum
  vs Kanban vs Shape Up", "reconcile progress", produce status or RAID reports,
  or verify evidence-based completion.
disable-slash-command: true
---

# Project Management Delivery Knowledge Centre

Tracker-agnostic guidance for writing, auditing, decomposing, planning, and reporting technical work. Treat linked references as team-adaptable practices, not universal mandates.

## Intent Routing Hub (1-Hop)

| Task / Intent | Workflow | References, Templates & Scripts |
|---|---|---|
| Write or tighten a technical ticket, story, bug, task, spike, or epic | `@workflows/write-ticket.md` | `@references/ticket-writing.md`, `@templates/ticket.md` |
| Audit backlog readiness, acceptance criteria, sizing, or dependencies | `@workflows/audit-tickets.md` | `@references/ticket-auditing.md`, `@templates/ticket-audit.md`, `@scripts/validate_dag.py` |
| Decompose an epic into vertical slices and validate a dependency DAG | `@workflows/decompose-and-validate.md` | `@references/ticket-writing.md`, `@templates/ticket.md`, `@scripts/validate_dag.py` |
| Choose Scrum, Kanban, Scrumban, Shape Up, or trunk-based delivery | `@workflows/choose-workflow.md` | `@references/workflow-methodologies.md` |
| Track progress, produce status/RAID reports, or reconcile tracker, PRs, and code | `@workflows/reconcile-progress.md` | `@references/tracking-and-reporting.md`, `@templates/progress-report.md`, `@scripts/validate_dag.py` |

## Core Rules

- **Outcome before implementation**: Explain who benefits and why the result matters. Implementation notes MUST NOT replace observable behavior.
- **Testability**: Every acceptance criterion MUST identify an initial state, action or event, and deterministic observable outcome.
- **Vertical slices**: Prefer one thin end-to-end behavior over horizontal database/API/UI tickets. Split items above the team's agreed capacity (`<= 3.0 pt` default).
- **Separate scope from execution**: Parent/child links express containment; `depends_on` edges express execution order.
- **Ground truth over claimed status**: Reconcile tracker state with branch/PR state and code/test evidence. NEVER treat labels, closure, or merged PRs alone as completion.
- **Uncertainty**: Use time-boxed spikes for unknowns with an explicit learning question and exit decision; do not silently turn a spike into open-ended delivery work.
- **Evidence & explicit gaps**: Cite exact files, lines, tests, commits, PRs, or tracker IDs. Mark unavailable facts `[UNKNOWN]` or `[VERIFY]` — never invent certainty or default unverified checks to passing.
- **Read-only on audit; preview before mutation**: Do not rewrite tickets during a review-only request; present a dry-run preview and obtain explicit approval before modifying trackers or plans.

## Black-Box Script (`<skill-dir>/scripts/`)

| Script | Invocation | Purpose | Run When | Output Schema |
|---|---|---|---|---|
| `@scripts/validate_dag.py` | `python3 <skill-dir>/scripts/validate_dag.py [--input <tickets.json>] [--max-points 3.0] [--json] [--self-test]` | Validate ticket DAG cycles (Kahn's algorithm), unknown dependencies, Won't-Do blockers, sequencing breaches, sizing warnings, status rollup, ready frontier, in-progress/blocked lists, and critical path (reads stdin if `--input` is omitted) | Decomposing an epic into tickets, auditing multi-ticket dependencies, or reconciling progress and execution order | JSON `{ok, acyclic, ticket_count, max_points, status_summary, topological_order, cycle_nodes, ready_frontier, in_progress, blocked, critical_path, critical_path_points, wont_do_blockers, sequencing_breaches, warnings, gaps}` (exit `0` pass / `1` invalid input / `2` cycle, gap, Won't-Do blocker, or sequencing breach) |

Input JSON accepts a ticket array `[...]` or `{"tickets": [...]}` with fields `id`, `title`, `status`, `points`, and `depends_on`.
