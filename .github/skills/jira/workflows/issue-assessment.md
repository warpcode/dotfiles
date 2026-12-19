# Jira Issue & Epic Assessment Workflow

Read-only procedure for retrieving Jira hierarchy/dependency context in one snapshot and verifying acceptance criteria against pinned repository code.

---

## 1. Gather Jira Context in One Snapshot

Run `<skill-dir>/scripts/issue_bundle.py <KEY> --out /tmp/jira-<KEY>.json` (or omit `--out` for single small issues) to retrieve in one call:
- Selected issue (`summary`, `status`, `description`, `comment`, `attachment`, `subtasks`, `issuelinks`).
- Direct children (`parent = "<KEY>"` across all pages) and missing subtasks.
- Explicit `gaps[]` for any unreadable sub-fetch or incomplete pagination.

### Scoping Rules
- **Epic / Parent Initiative**: Verify the epic **and every direct child and subtask**. Keep `issuelinks` (`Blocks` / `is blocked by`) as contextual dependencies, separate from epic deliverables.
- **Story / Task / Bug**: Verify the selected issue and its subtasks/direct links. Do not silently expand scope to the entire parent epic unless requested.
- **Linked External Artifacts**: For Figma URLs, Confluence specs, or linked design docs, use the appropriate tool/MCP server; if unauthenticated or unavailable, record the exact access gap rather than claiming review.

---

## 2. Build 1:1 Criterion Matrix Before Reading Code

Extract every acceptance criterion, bullet, and design requirement into a flat matrix before inspecting source files:
- **One Key, One Requirement**: Preserve every direct child and subtask key as its own row even if marked `Done`/`Closed`. Never merge distinct keys or compound criteria.
- **Label Ambiguity**: If requirements are missing or ambiguous, mark them explicit gaps rather than inventing criteria from a title.

---

## 3. Verify Against Pinned Repository Source

Inspect implementation files, call sites, and tests at the target branch/commit (and open PR revisions if supplied):

| Classification | Definition |
|---|---|
| **`Visible`** | Concrete implementation establishing the criterion is present and wired into active execution paths (`file:line` cited). |
| **`Partially visible`** | Partial implementation exists, but an edge case, integration link, error path, or sub-requirement is missing. |
| **`Not visible`** | No supporting implementation exists in source, or requirements are too ambiguous to verify. |
| **`External`** | Managed outside repository code (SaaS/infra configuration) and not established in source. |

### Evidence & Read-Only Rules
- **No Claim-by-Status**: Jira status, comments, or merged PRs never replace `file:line` source evidence.
- **Read-Only Discipline**: Never modify files, check out branches in the working tree, or mutate Jira/GitHub.
- **Completeness Gate**: Verify 1:1 row accounting (`reported rows == extracted criteria`), report every non-empty `gaps[]` entry, and group findings concisely by visibility status.
