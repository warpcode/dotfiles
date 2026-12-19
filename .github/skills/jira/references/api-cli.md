# Jira CLI & REST API v3 Reference

Reference guide for `@scripts/main.py` subcommands, JQL patterns, pagination, and safety boundaries.

---

## Configuration & Auth

`@scripts/main.py`, `@scripts/issue_bundle.py`, and `@scripts/report_rollup.py` resolve:
- `JIRA_URL` (e.g., `https://company.atlassian.net`)
- `JIRA_USER` (account email)
- `JIRA_API_TOKEN` (or `JIRA_API_KEY`)
- `JIRA_PROJECT` (default project key)

Values come from environment variables, CLI flags (`--url`, `--user`, `--token`, `--project`), or an optional `DF_SECRET_GET_CMD` resolver hook. Never echo or print credentials.

---

## Subcommand Examples

Always invoke via `<skill-dir>/scripts/main.py`:

```bash
# Search issues (defaults to 50; use --max-results 10 for quick checks or --all-pages for complete coverage)
python3 <skill-dir>/scripts/main.py jql "project = PROJ AND status = 'In Progress' ORDER BY updated DESC" --max-results 10
python3 <skill-dir>/scripts/main.py jql "project = PROJ" --all-pages --expand changelog --out /tmp/jira-proj.json

# Manual pagination with nextPageToken (do not use startAt)
python3 <skill-dir>/scripts/main.py jql "project = PROJ" --max-results 50 --param nextPageToken=TOKEN

# Bulk-fetch specific issue keys
python3 <skill-dir>/scripts/main.py issues PROJ-123 PROJ-456 --fields "summary,status,description,assignee,priority,comment"
python3 <skill-dir>/scripts/main.py issues PROJ-123 --expand changelog

# Metadata & users discovery
python3 <skill-dir>/scripts/main.py fields "Story Points"
python3 <skill-dir>/scripts/main.py statuses --category "In Progress"
python3 <skill-dir>/scripts/main.py types
python3 <skill-dir>/scripts/main.py priorities
python3 <skill-dir>/scripts/main.py resolutions
python3 <skill-dir>/scripts/main.py projects
python3 <skill-dir>/scripts/main.py users "alice"

# Direct read-only GET call (relative paths only; absolute URLs are rejected)
python3 <skill-dir>/scripts/main.py call GET "/rest/api/3/issue/PROJ-123/transitions"
```

---

## Common JQL Patterns

- **By Assignee**: `assignee = currentUser()` or `assignee = "user@example.com"`
- **By Status**: `status in ("To Do", "In Progress")`
- **By Epic / Parent**: `parent = "PROJ-100" ORDER BY key ASC`
- **Text Search**: `text ~ "search term"`
- **Project + Type**: `project = "PROJ" AND issuetype = "Bug"`

## Safety & Output Rules

- Use `--out <file>` whenever passing `--all-pages` or `--expand changelog` over large issue sets so stdout does not truncate.
- When exporting JQL JSON via `main.py jql` for `report_rollup.py --input`, also pass `--full-issue` if custom estimate fields are needed, and export `main.py statuses --out <statuses.json>` alongside it (unless using `report_rollup.py --jql --out`, which embeds `status_map`).
- `call` rejects `POST`/`PUT`/`DELETE` and rejects absolute URLs so credentials cannot leak to external hosts.
- Quote JQL strings carefully and inspect `gaps[]` if `isLast` or `status_map` encountered an error.
