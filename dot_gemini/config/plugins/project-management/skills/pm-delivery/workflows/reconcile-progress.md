# Reconcile Progress

1. Load `@references/tracking-and-reporting.md`.
2. Gather the supplied tracker export and normalize statuses into `OPEN`, `IN_PROGRESS`, `BLOCKED`, `DONE`, and `WONT_DO`.
3. Gather supplied branch, commit, PR, code, test, and deployment evidence; mark unavailable sources explicitly rather than assuming completion.
4. Build a 1:1 criterion evidence matrix (one ticket acceptance criterion per row) and label each criterion `VISIBLE`, `PARTIAL`, `NOT_VISIBLE`, or `EXTERNAL` with cited `file:line`, test, PR, or `[VERIFY]` gap (checking for stubbed or unwired code).
5. Run `@scripts/validate_dag.py` (`python3 <skill-dir>/scripts/validate_dag.py --input <file> [--max-points 3.0] --json`) and report status rollup, ready frontier, critical path, cycles, unknown dependencies, Won't-Do blockers, and sequencing breaches.
6. Classify three-way discrepancies using `PREMATURE_CLOSURE`, `STALE_TRACKER`, `PHANTOM_COMPLETION`, `SCOPE_CREEP`, and `ORPHANED_BRANCH`.
7. Render `@templates/progress-report.md` with RAID items, flow metrics (median + sample count where available), and requested decisions.
8. Present exact dry-run reconciliation updates; do not mutate trackers or plans until explicitly approved.
