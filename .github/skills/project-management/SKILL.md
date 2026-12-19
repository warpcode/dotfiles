---
name: project-management
description: >
  Tracker-agnostic engineering planning, ADRs, ticket decomposition, and
  three-way progress verification. Use when authoring or validating technical
  specs, RFCs, PRDs, EARS requirements, or MADRs with fitness functions;
  decomposing epics into vertically sliced tickets (<= 3 pt) and dependency
  DAGs; auditing epic or issue progress and acceptance criteria against code; or
  checking dependency compliance.
---

# Project Management Knowledge Centre

Tracker-agnostic planning, Architecture Decision Records, vertical ticket slicing, DAG validation, and three-way ground-truth progress reconciliation across GitHub Issues, Jira, Linear, or optional `docs/plans/`.

## Intent Routing Hub (1-Hop)

| Task / Intent | Workflow | References & Templates |
|---|---|---|
| Author or validate RFC, PRD, `SPEC.md`, EARS, or Definition of Ready | `@workflows/author-spec.md` | `@references/specs-and-rfcs.md`, `@templates/SPEC.md`, `@templates/DECISIONS.md`, `@templates/REVISIONS.md`, `@templates/tech-spec.md`, `@templates/prd.md`, `@templates/ticket-task.md` |
| Author, evaluate, or supersede MADR in `docs/adr/` | `@workflows/author-adr.md` | `@references/adr-guide.md`, `@templates/adr.md` |
| Decompose epic/RFC into `<= 3 pt` vertical slices, DAG, and branch strategy | `@workflows/decompose-epic.md` | `@references/tickets-and-dags.md`, `@templates/epic.md`, `@templates/story.md`, `@templates/task.md`, `@scripts/validate_dag.py` |
| Reconcile Tracker <-> Branch/PR Stack <-> Code & verify criteria | `@workflows/reconcile-progress.md` | `@references/tracking-and-evidence.md`, `@references/criterion-evidence-verification.md`, `@templates/progress-report.md`, `@scripts/validate_dag.py` |

## Black-Box Script (`<skill-dir>/scripts/`)

| Script | Invocation | Purpose | Run When | Output Schema |
|---|---|---|---|---|
| `@scripts/validate_dag.py` | `python3 <skill-dir>/scripts/validate_dag.py --input <tickets.json> --json` | Detect cycles (Kahn's algorithm), check `> 3.0 pt` sizing and Won't-Do blockers, and compute `ready_frontier` and `critical_path` | Decomposing an epic DAG or auditing dependency compliance | JSON `{ok, acyclic, ticket_count, topological_order, cycle_nodes, ready_frontier, blocked, critical_path, critical_path_points, wont_do_blockers, warnings, gaps}` (exit `0`/`1`/`2`) |

## Core Invariants

- **One-way doors require ADRs**: Every accepted `ADR-*` requires ranked `P0`/`P1`/`P2` forces, rejected alternatives, and a runnable automated fitness function; never overwrite accepted ADRs in place.
- **Vertical slices <= 3.0 pt**: Split `>= 5.0 pt` items; separate containment (`Parent`/`Sub-issue`) from execution edges (`Depends on`/`Blocked by`).
- **Code ground truth over claimed status**: Never treat `Done`/`Closed` status or merged PRs as criterion completion without `file:line` source evidence.
- **Tracker-agnostic**: Consume external issue dumps or delegate to `github` (and read-only Jira inspection via `jira-api` / `jira` lookup, using external CLI/export for Jira writes) without coupling specs to one tracker.
