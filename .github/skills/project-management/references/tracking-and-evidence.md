# Progress Tracking, Ground-Truth Code Auditing & Compliance Guide

Guidelines for service-agnostic three-way progress tracking, code ground-truth verification, violation detection, and governance reconciliation.

---

## 1. Service-Agnostic Ingestion & Status Normalization

`project-management` tracking is tracker-blind: it consumes issue data from **any** source (GitHub Issues, Jira, Linear, Redmine, CSV/JSON/Markdown dumps) via dedicated adapters (`github`, `jira-api` / `jira`) or raw exports, and reconciles it against **Branch / PR Stack Trees**, **Codebase Ground Truth**, and optional `docs/plans/` + `docs/adr/`.

| Canonical Field | Synonyms / Common Keys | Target Meaning |
|---|---|---|
| `Identifier` | `id`, `key`, `issue_key`, `number`, `slug` | Unique tracker ID (`PROJ-123`, `#45`) |
| `Title` | `title`, `summary`, `name`, `subject` | Concise statement of work |
| `Status` | `status`, `state`, `stage`, `column`, `resolution` | Normalized below |
| `Type` | `type`, `issue_type`, `kind`, `category` | Epic, Story, Task, Bug, Spike |
| `Estimate` | `points`, `story_points`, `estimate`, `size` | Story points |
| `Dependencies` | `depends_on`, `blocked_by`, `issuelinks`, `links` | Upstream prerequisites |
| `Target Scope` | `files`, `paths`, `target_files`, `components` | Code paths planned/touched |
| `Links / PRs` | `pr`, `prs`, `pull_request`, `commits`, `branches` | Code changes linked to item |

Normalize workflow statuses to four canonical states:
- **`OPEN`**: Open, Backlog, To Do, Ready, Proposed, New, Triaged
- **`IN_PROGRESS`**: In Progress, In Dev, Doing, Started, WIP, In Review, Review
- **`BLOCKED`**: Blocked, On Hold, Waiting, Impeded, Paused
- **`DONE`**: Done, Closed, Resolved, Complete, Merged, Shipped, Fixed

---

## 2. Three-Way State Reconciliation

Audit alignment across **Tracker State**, **Branch / PR Stack Tree**, and **Codebase Ground Truth** (plus optional `SPEC.md`):

| Discrepancy Pattern | Classification | Meaning |
|---|---|---|
| Tracker `DONE` / PR open or unmerged | **Premature Closure** | Ticket closed before code landed on target base. |
| PR merged / Tracker `OPEN` or `IN_PROGRESS` | **Stale Tracker** | Code landed, but tracker state was never updated. |
| PR merged / Code missing or stubbed | **Phantom / Unwired Completion** | PR merged without satisfying criterion or wiring into runtime path. |
| Code present / No tracker item | **Scope Creep / Untracked Work** | Repository changes lack an owning issue or requirement. |
| Branch or PR exists / No tracker item | **Orphaned Branch** | Active branch/PR has no linked epic, issue, or task. |

---

## 3. Five Violation Classes

Audit actively for all **five** distinct violation classes:

1. **Non-Goal (`NG-*`) Violations (Critical)**: Code or issues implementing explicitly excluded capabilities. Resolution: abandon/revert, or formally revise the plan/spec with explicit user approval.
2. **Architectural Contradictions (`ADR-*`, `DT-*`, `REJ-*`)**: Reviving rejected alternatives, bypassing decision trees, or failing active ADR fitness functions. Resolution: pause until redesigned or ADR superseded via `@workflows/author-adr.md`.
3. **Sequencing & Dependency Breaches**:
   - Downstream item `IN_PROGRESS` or `DONE` while upstream prerequisite lacks merged code.
   - Downstream PR targets default branch while upstream dependency PR is unmerged.
   - Stacked PR `baseRefName` mismatches its upstream dependency branch, or merged out of order.
   - Dependency cycle exists (`A -> ... -> A`) — verified with `@scripts/validate_dag.py`.
4. **Stub / Unwired Code**: Functions, modules, or CLI handlers exist and compile but are never invoked from active entrypoints or covered by assertions. Keep criteria `Partially visible` or `Not visible` until wired end-to-end.
5. **Scope Creep & Phantom Work**: Unmapped issues, branches, or code additions lacking `G-*` / `REQ-*` coverage. Resolution: extract into a separate approved plan/issue or reject.

---

## 4. Governance Gates & Evidence Links

- **Unvalidated Assumptions (`ASM-*`)**: Flag active requirements depending on untested assumptions.
- **Open Blocking Questions (`Q-*`)**: Block work on requirements with unanswered `Blocking: Yes` questions.
- **Unmitigated High Risks (`RSK-*`)**: Require an assigned mitigation task for high-impact risks.
- **Evidence Format**: Populate completed tasks with clickable PR/ticket links (`[PR #142](url)`, `[PROJ-101](url)`) and literal commit SHAs (`Commit \`7fa489b\``), verifying commit existence in VCS history (`git cat-file -e <sha>^{commit}`) and discovering linked work via VCS/tracker adapters (`git-expert`, `github`, `jira-api` / `jira`).
