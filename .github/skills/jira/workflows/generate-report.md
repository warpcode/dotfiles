# Jira Delivery & Health Reporting Workflow

Step-by-step checklist for generating evidence-based aging, blocker, workload, epic-progress, status-revisit, and standup reports.

---

## 1. Gather & Aggregate in One Pass

Run `<skill-dir>/scripts/report_rollup.py` with full pagination instead of manually tallying multi-page JQL output in context:
- **Live query**: `python3 <skill-dir>/scripts/report_rollup.py --jql "<JQL>" [--estimate-field <customfield_id>] [--out /tmp/jira-raw.json]`
- **Pre-exported JQL JSON**: `python3 <skill-dir>/scripts/report_rollup.py --input <issues.json> [--statuses <statuses.json>] [--estimate-field <customfield_id>]` (pass `--full-issue` when exporting via `main.py jql` if you need custom estimate fields, and pass `--statuses` from `main.py statuses` when `<issues.json>` omits `status_map`; `report_rollup.py --jql --out` embeds `status_map` automatically).

Discover custom estimation fields first via `python3 <skill-dir>/scripts/main.py fields "Story Points"` (or `"Estimate"`) when workload/points totals are requested.

---

## 2. Select Report Recipe & Template

Apply `@templates/reports.md` and `@references/reporting-metrics.md` for the requested report type:

| Report Type | Primary Fields From `report_rollup.py` | Presentation Rules |
|---|---|---|
| **Queue Aging & Handoffs** | `aging_non_done`, `status_counts` | Sort by current-status duration descending; state the `time_basis`. |
| **Blockers** | `blockers` | Include assignee, duration, and latest recorded comment; do not infer blame from transition authors. |
| **Workload & Flow** | `workload_by_assignee`, `repeat_status_visits` | Group counts and estimates by assignee; treat repeat visits as workflow signals, not individual performance scores. |
| **Epic Progress** | `completion_pct`, `category_counts`, `observed_lead_time`, `blockers`, `aging_non_done` | Query `parent = <EPIC_KEY>`; define denominator and separate observed lead times from forecasts. |
| **Status Revisit Review** | `repeat_status_visits` | Show transition/visit counts as evidence; avoid calling them rework unless history confirms. |
| **Developer / Daily / Standup** | `blockers`, `aging_non_done`, `workload_by_assignee`, `category_counts` | Follow `@templates/reports.md`; mark non-Jira context (PRs, plans) unavailable unless supplied. |

---

## 3. Presentation & Integrity Gate

- State the as-of date, JQL scope, reporting window, and `time_basis` explicitly.
- Surface every `gaps[]` entry (incomplete pagination, missing `status_map`, missing changelog metrics, missing permissions) prominently.
- Include issue keys in all tables so every row is traceable.
