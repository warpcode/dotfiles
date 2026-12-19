---
name: jira
description: >
  Unified Jira integration, read-only issue assessment, and project reporting
  skill. Use when searching Jira with JQL, fetching Jira issues or fields,
  calling read-only Jira REST endpoints, assessing whether a Jira ticket or epic
  is implemented in repository code, or generating Jira aging, blocker, workload,
  epic-progress, and standup reports.
---

# Jira Knowledge Centre

Read-only Jira REST integration, issue-to-code progress verification, and delivery reporting.

## Intent Routing Hub (1-Hop)

| Task / Intent | Workflow | References & Templates | Primary Script |
|---|---|---|---|
| Search JQL, fetch issues, inspect fields/statuses/users, GET API call | — | `@references/api-cli.md` | `@scripts/main.py` |
| Assess Jira issue/epic progress against repository code | `@workflows/issue-assessment.md` | `@references/api-cli.md` | `@scripts/issue_bundle.py` |
| Generate aging, blocker, workload, epic, revisit, or standup report | `@workflows/generate-report.md` | `@references/reporting-metrics.md`, `@templates/reports.md` | `@scripts/report_rollup.py` |

## Black-Box Scripts (`<skill-dir>/scripts/`)

Run scripts with `--help` or `--self-test` without reading source code. All scripts resolve `JIRA_URL`, `JIRA_USER`, `JIRA_API_TOKEN`, and `JIRA_PROJECT` from env vars (or optional `DF_SECRET_GET_CMD`); never print or request credentials.

| Script | Invocation | Purpose | Run When | Output Schema |
|---|---|---|---|---|
| `@scripts/main.py` | `python3 <skill-dir>/scripts/main.py jql\|issues\|fields\|statuses\|types\|priorities\|resolutions\|projects\|users\|call ... [--all-pages] [--out <file>]` | Read-only Jira REST v3 CLI queries and metadata discovery | Running targeted JQL searches, inspecting fields/statuses, or making a relative `GET` API call | JSON `{isLast, resultsOnPage, nextPageToken, issues, gaps?}` (or key/value map for metadata) |
| `@scripts/issue_bundle.py` | `python3 <skill-dir>/scripts/issue_bundle.py <KEY> [--out <file>]` | Gather target issue, direct children (`parent = KEY`), subtasks, `issuelinks`, and attachments in one snapshot | Assessing a Jira issue or epic's progress against code | JSON `{key, issue, children, subtasks, issuelinks, attachments, gaps}` |
| `@scripts/report_rollup.py` | `python3 <skill-dir>/scripts/report_rollup.py (--input <file.json> \| --jql "<query>") [--estimate-field <id>] [--out <raw.json>]` | Paginate changelog-expanded issues and aggregate aging, blockers, workload, completion %, and repeat status visits | Generating any Jira aging, blocker, workload, epic, revisit, or standup report | JSON `{total_issues, completion_pct, time_basis, status_counts, category_counts, observed_lead_time, blockers, aging_non_done, workload_by_assignee, repeat_status_visits, gaps}` |

## Hard Boundaries

- **Read-only guarantee**: `call` permits `GET` only on relative Jira endpoints; never mutate Jira state, switch branches, or edit repo files during assessment/reporting.
- **Report gaps explicitly**: Surface any non-empty `gaps[]`, `isLast: false`, or missing `status_map` directly in conclusions rather than inferring passing/zero counts.
- **No claim-by-status**: Jira status (`Done`/`Closed`), merged PRs, or comments never prove implementation without `file:line` source evidence.
