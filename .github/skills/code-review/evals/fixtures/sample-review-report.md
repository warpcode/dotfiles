## Review Summary
- **Target**: `evals/fixtures/sample-pr.diff`
- **Base -> Head**: `main -> feat/admin-reset (abc1234)`
- **Mode**: `full` (escalated from standard: `surface_tag:auth`, `surface_tag:db-migration`)
- **Verdict**: `REQUEST_CHANGES`
- **High**: 1 | **Medium**: 2 | **Low**: 1

## Premise & Requirements
- **Premise Verdict**: `VALID` — Adds admin reset handler, session `last_seen_at` index migration, and unit test.
- **Linked Issue / Spec**: N/A (no tracker link provided)

| Criterion / Requirement | Status | Evidence |
|---|---|---|
| N/A | N/A | No linked issue or ADR provided |

## 12-Domain Coverage Ledger

| ID | Domain | Status | Evidence / Notes |
|---|---|---|---|
| D1 | Correctness, Logic & Edge Cases | PASS | Checked null user guard in `src/auth/admin.ts:L12` |
| D2 | Concurrency, Async & Resource Lifecycle | N/A | No async, locking, or resource handles introduced |
| D3 | Security, Auth & Data Protection | FINDING (1) | Missing role authorization check in `src/auth/admin.ts:L16` |
| D4 | Architecture, Contracts & Blast Radius | PASS | `handleAdminReset` signature unchanged; callers unaffected |
| D5 | Data Layer, Persistence & Migrations | FINDING (1) | Non-concurrent index creation in `migrations/0042_add_sessions_index.sql:L2` |
| D6 | Performance, Scalability & Complexity | PASS | Single indexed lookup; lock concern tracked under D5 |
| D7 | Reliability, Observability & Ops | PASS | Existing unauthenticated error path preserved |
| D8 | Infrastructure, Containers & CI/CD | N/A | No Docker, Compose, shell, or CI workflow files modified |
| D9 | Frontend, UX & Accessibility | N/A | Backend handler, migration, and unit test only |
| D10 | Maintainability, Conventions & Hygiene | FINDING (1) | Leftover `console.log` debug call in `src/auth/admin.ts:L15` |
| D11 | Dependencies & Supply Chain | N/A | No dependency manifests or lockfiles modified |
| D12 | Diff Integrity & Merge Semantics | GAP | Git history checks unavailable in `--diff-file` mode |

## Dynamic Verification Evidence

| Check | Command / Tool | Exit | Result |
|---|---|---|---|
| Snapshot | `review_snapshot.py --diff-file evals/fixtures/sample-pr.diff --json` | `0` | 3 files changed; tags `auth`, `db-migration`, `tests`; 1 `console_log` artifact hit |
| Tests / Lint | N/A | N/A | Diff fixture only; no runnable repo worktree attached |
| Mutation / CI Discovery | N/A | N/A | Weak assertion flagged statically from diff fixture |

## Prior Thread Reconciliation

N/A (no PR review threads apply).

## Findings

#### [Severity: High] Missing authorization check on admin reset endpoint
- **Location**: `src/auth/admin.ts:L16`
- **Domain**: D3
- **Description**: `handleAdminReset` verifies only that `user` is truthy (`!user`) before calling `resetUserAccount(req.body.targetId)`. No admin role or permission check is enforced.
- **Impact**: Any authenticated non-admin user can trigger account resets for arbitrary `targetId` values.
- **Proposed Solution**: Enforce role authorization (e.g., `if (!user.roles.includes("admin")) throw new ForbiddenError();`) before calling `resetUserAccount`.

#### [Severity: Medium] Non-concurrent index creation locks writes on `sessions`
- **Location**: `migrations/0042_add_sessions_index.sql:L2`
- **Domain**: D5
- **Description**: `CREATE INDEX idx_sessions_last_seen_at ON sessions (last_seen_at);` acquires a `SHARE` lock on `sessions`, blocking writes until the index build finishes.
- **Impact**: Production login and session-update writes may stall or time out during deployment on a large `sessions` table.
- **Proposed Solution**: Use `CREATE INDEX CONCURRENTLY idx_sessions_last_seen_at ON sessions (last_seen_at);` outside a transaction block.

#### [Severity: Medium] Weak unit test assertion does not verify authorization or target user
- **Location**: `tests/admin.test.ts:L10`
- **Domain**: D1
- **Description**: The test asserts only `Boolean(result) === true` without verifying role denial for non-admin users or that `resetUserAccount` received `req.body.targetId`.
- **Impact**: Authorization bypasses and incorrect target forwarding will pass the test suite silently.
- **Proposed Solution**: Add assertions verifying non-admin rejection and exact `resetUserAccount` call arguments.

#### [Severity: Low] Leftover debug `console.log` in production auth handler
- **Location**: `src/auth/admin.ts:L15`
- **Domain**: D10
- **Description**: `console.log("admin reset requested", user.id);` writes unstructured debug output directly to stdout from a production handler.
- **Impact**: Bypasses structured logging and audit sinks.
- **Proposed Solution**: Remove `console.log` or replace with the structured audit logger.

## Verification Gaps & Open Questions

- Git history checks (`blob_identical_to_base`, `same_path_exists_on_base`, `self_reverting_paths`) could not run because input was a standalone `--diff-file`.
- Automated tests and mutation verification were not executed because no runnable repository worktree was supplied.
