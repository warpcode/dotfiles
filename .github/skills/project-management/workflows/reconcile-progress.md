# Three-Way Progress Reconciliation Workflow

Tracker-agnostic procedure for auditing epic/issue completion across Tracker State, VCS/PR Stack Tree, and Codebase Ground Truth.

---

## 1. Gather & Normalize Inputs

1. Collect issue/epic hierarchy and dependency links from the active tracker (`github`, `jira-api` / `jira`, or raw JSON/CSV/Markdown export) and normalize statuses to `OPEN`, `IN_PROGRESS`, `BLOCKED`, `DONE` (`@references/tracking-and-evidence.md`).
2. Gather matching branches, commits, and PR stack metadata via `git-expert` / `github` (or provided VCS dump).
3. Validate the ticket dependency graph with `@scripts/validate_dag.py` to detect cycles or sequencing inversions.

---

## 2. Reconcile Three Ways & Verify Criteria in Code

1. Apply `@references/criterion-evidence-verification.md` to build a 1:1 criterion matrix (one issue key + one testable requirement per row) **before** reading source code.
2. Inspect pinned repository source (`file:line`, call-site wiring, tests) and classify each row `Visible`, `Partially visible`, `Not visible`, or `External`. Never accept `Done`/`Closed` status or merged PRs without code evidence.
3. Classify tracker/VCS/code discrepancies (`Premature Closure`, `Stale Tracker`, `Phantom / Unwired Completion`, `Scope Creep`, `Orphaned Branch`).
4. Audit all **five violation classes** (`NG-*` violations, `ADR-*`/`DT-*`/`REJ-*` contradictions, sequencing breaches, stub/unwired code, scope creep) plus governance gates (`ASM-*`, `Q-*`, `RSK-*`).

---

## 3. Report & Propose Updates

1. Render findings via `@templates/progress-report.md`, citing exact `file:line`, PR URLs, commit SHAs, and any retrieval/access `gaps[]`.
2. Present discrepancies and proposed status or PR base corrections (recommended action first); mutate tracker items or `SPEC.md` only after explicit approval.
