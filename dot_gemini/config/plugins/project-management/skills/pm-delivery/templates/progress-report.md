# Progress & Reconciliation Report: `<Scope / Epic / Initiative>`

- **Audit Date**: YYYY-MM-DD
- **Overall Health**: `On Track` | `At Risk` | `Off Track` | `Incomplete Evidence`
- **Tracker Source**: `<export file, query, or record count>` (or `None provided`)
- **VCS / PR Source**: `<branch/PR list or repo ref>` (or `None provided`)
- **Code / Test Path**: `<path-to-repo-or-worktree>` (or `None provided`)
- **Estimate Scale**: `<team-relative scale, e.g. story points>` *(not hours or individual productivity)*

---

## 1. Executive Health & Progress Summary

| Canonical Status | Tickets | Points *(team-relative)* | Share |
|---|---:|---:|---:|
| **DONE** *(verified)* | `<n>` | `<x.x>` | `<%>` |
| **IN_PROGRESS** | `<n>` | `<x.x>` | `<%>` |
| **OPEN** | `<n>` | `<x.x>` | `<%>` |
| **BLOCKED** | `<n>` | `<x.x>` | `<%>` |
| **WONT_DO** | `<n>` | `<x.x>` | — |
| **Total Active Scope** | **`<n>`** | **`<x.x>`** | **`100.0%`** |

- **Unestimated Tickets**: `<count and IDs, or None>`
- **Completed Outcomes (Verified)**: `<bulleted outcomes with evidence links>`
- **Milestone Exit Criteria**:

| Milestone | Status | Exit Criteria Met / Total | Blocking Reason or Gap |
|---|---|---|---|
| `<Milestone>` | `<Status>` | `<m>/<t>` | `<reason or None>` |

---

## 2. Dependency DAG & Flow Summary (`validate_dag.py`)

- **Command Run**: `python3 <skill-dir>/scripts/validate_dag.py --input <file> --json` (exit `<0|1|2>`)
- **Ready Frontier**: `<IDs or None>`
- **In Progress**: `<IDs or None>`
- **Blocked**: `<IDs with waiting_on / status reason, or None>`
- **Critical Path**: `<ID -> ID>` (`<x.x>` pt)
- **DAG Defects**:
  - Cycles: `<cycle_nodes or None>`
  - Unknown dependencies: `<gaps or None>`
  - Won't-Do blockers: `<wont_do_blockers or None>`
  - Sequencing breaches: `<sequencing_breaches or None>`
  - Sizing / metadata warnings: `<warnings or None>`
- **Flow Metrics (Optional — stable workflow only)**: Lead time median `<val>` (`n=<count>`), Cycle time median `<val>` (`n=<count>`), Throughput `<val/period>` (or `Not supplied`).

---

## 3. Three-Way Reconciliation & Discrepancies

Compare Tracker State, Branch/PR State, and Code/Test Ground Truth. Classify every mismatch using `PREMATURE_CLOSURE`, `STALE_TRACKER`, `PHANTOM_COMPLETION`, `SCOPE_CREEP`, or `ORPHANED_BRANCH`.

| Ticket / Branch / PR | Tracker Status | Branch / PR State | Code / Test Truth | Discrepancy Code | Evidence / Gap |
|---|---|---|---|---|---|
| `<ID / #PR>` | `<Canonical>` | `<branch, base, merged?>` | `<verified / partial / missing / unwired>` | `<code or NONE>` | `<file:line, test, commit, or [VERIFY]>` |

### Guardrail Verification Status

Set each check explicitly to `PASS`, `FAIL`, or `UNVERIFIED` — never leave unverified checks marked passing.

- [ ] **Sequencing & Dependency Compliance**: `UNVERIFIED` — `<details or validate_dag.py evidence>`
- [ ] **Stub / Unwired Code Check**: `UNVERIFIED` — `<active callers/routes verified or unwired symbols cited>`
- [ ] **Scope & Provenance Check**: `UNVERIFIED` — `<unmapped PRs/commits/tickets or none observed>`
- [ ] **External / Deployment Evidence**: `UNVERIFIED` — `<links or [VERIFY] gaps>`

---

## 4. Criterion Evidence Matrix

Label every acceptance criterion `VISIBLE`, `PARTIAL`, `NOT_VISIBLE`, or `EXTERNAL` per `@references/tracking-and-reporting.md`.

| Ticket | Acceptance Criterion | Label | Evidence (`file:line`, test, PR, or gap) |
|---|---|---|---|
| `<ID>` | `<Given ..., when ..., then ...>` | `VISIBLE` \| `PARTIAL` \| `NOT_VISIBLE` \| `EXTERNAL` | `<path:line + test command or [VERIFY] gap>` |

---

## 5. RAID Register (Risks, Assumptions, Issues, Dependencies)

| Type | Item | Impact | Owner | Mitigation / Next Step | Due Date |
|---|---|---|---|---|---|
| `Risk` \| `Assumption` \| `Issue` \| `Dependency` | `<description>` | `High` \| `Medium` \| `Low` | `<name or [UNKNOWN]>` | `<action>` | `<YYYY-MM-DD or [UNKNOWN]>` |

---

## 6. Requested Decisions & Dry-Run Reconciliation Plan

### Requested Decisions
- `<Decision needed>` — **Owner**: `<name or [UNKNOWN]>` · **Due**: `<YYYY-MM-DD or [UNKNOWN]>`

### Proposed Updates (Dry-Run — Awaiting Approval)
Do not mutate external trackers or plans until explicitly approved:

- [ ] `<Tracker / Plan>`: `<exact status, dependency, or evidence link update>`
- [ ] `<Follow-up ticket or fix>`: `<exact scope to close PHANTOM_COMPLETION or PREMATURE_CLOSURE>`
