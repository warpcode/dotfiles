# Reconcile Progress

1. Gather a tracker export and normalize statuses.
2. Gather branch, commit, PR, code, test, and deployment evidence.
3. Build a criterion matrix one ticket criterion per row.
4. Inspect evidence and label each criterion `VISIBLE`, `PARTIAL`, `NOT_VISIBLE`,
   or `EXTERNAL`.
5. Run the dependency validator and report cycle or sequencing defects.
6. Classify tracker/VCS/code discrepancies.
7. Render `@templates/progress-report.md`.
8. Recommend exact reconciliation updates; do not mutate trackers or plans
   until approved.
