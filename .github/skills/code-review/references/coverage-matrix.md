# 12-Domain Full-Coverage Matrix (D1–D12)

Canonical domain checklist for Phase 3 of `@workflows/full-coverage-review.md`. Every review report MUST include all 12 rows (`D1`–`D12`).

---

## Status Contract

| Status | Meaning | Requirement |
|---|---|---|
| `PASS` | Audited hunk + blast radius with no valid defect found | Brief note citing what was checked |
| `FINDING (n)` | `n` valid finding(s) logged under `## Findings` | Exact count must match finding entries tagged with that domain |
| `N/A` | Domain surface is absent from the change | Explicit rationale required (e.g., `No SQL/ORM or migration files touched`) |
| `GAP` | Domain applies but could not be fully verified | Explicit reason and missing evidence required (e.g., `Docker daemon unavailable`) |

Never omit a row or silently turn an unverified check into `PASS`.

---

## Domain Matrix

Activation tags match the deterministic `surface_tags` emitted by `@scripts/review_snapshot.py`.

| ID | Domain | Activation | Primary Defect Classes | Blast-Radius Checks | Composed Knowledge Centre |
|---|---|---|---|---|---|
| **D1** | Correctness, Logic & Edge Cases | Always | Control flow bugs, off-by-one/boundary errors, null/empty/Unicode handling, silent error swallowing, wrong exit codes, broken state invariants | Callers expecting prior return/exception contracts; shared state mutated across paths | `code-engineering` (`review-rubrics.md`) |
| **D2** | Concurrency, Async & Resource Lifecycle | Triggered: `concurrency` (also check on servers, workers, I/O loops) | Race conditions, deadlocks, lock ordering, missing timeouts/cancellation, unclosed FDs/connections/handles, memory leaks, retry storms | Shared mutable globals/caches, re-entrant callers, graceful shutdown paths | `code-engineering` (`review-rubrics.md`) |
| **D3** | Security, Auth & Data Protection | Always (deepened on `security-sensitive`, `auth`, `config-secrets`) | OWASP Top 10, SQL/OS/XSS/SSRF/template injection, authn/authz/IDOR bypasses, path traversal, weak crypto, hardcoded secrets, insecure headers, LAN-exposed listeners | Trust boundaries, middleware ordering, unauthenticated entrypoints, env/secret propagation | `code-security-audit` (`vulnerability-patterns.md`, `configuration-hardening.md`, `probe_tcp_bind.py`) |
| **D4** | Architecture, Contracts & Blast Radius | Always | SOLID/layer violations, tight coupling, breaking API/OpenAPI/CLI/config contract drift, dead code, orphaned references to emptied/deleted files | All static & dynamic callers/importers, CLI flag consumers, schema versions, re-exports | `code-engineering` (`clean-layers-and-solid.md`, `api-contracts-openapi.md`, `refactor-and-dead-code.md`, `dead-code-and-refactoring.md`) |
| **D5** | Data Layer, Persistence & Migrations | Triggered: `db-migration` | Non-zero-downtime migrations, missing `CONCURRENTLY`/table locks, unsafe backfills, missing rollback/down path, unindexed FKs, destructive `ON DELETE CASCADE`, transaction isolation bugs | ORM models vs schema drift, concurrent old/new app versions during rolling deploy, query plans | `code-engineering` (`orm-patterns.md`, `migration-hygiene.md`, `database-bottlenecks.md`) |
| **D6** | Performance, Scalability & Complexity | Always (deepened on hot paths, `code`, `db-migration`, `frontend-ui`) | N+1 queries, quadratic/exponential loops, unbounded reads/allocations, redundant subprocess/network calls, cache stampedes/stale invalidation, unverified speedup claims | Call frequency in loops/batch jobs, pagination limits, memory footprint on large inputs | `code-engineering` (`algorithmic-complexity.md`, `database-bottlenecks.md`, `caching-strategies.md`, `benchmark-verification.md`) |
| **D7** | Reliability, Observability & Ops | Triggered: `code`, `config-secrets`, `infra-docker`, `ci-workflow` (or `N/A` on pure docs/tests) | Missing structured/actionable errors, PII/secret leakage in logs, missing metrics/tracing hooks on critical paths, unsafe config defaults, non-idempotent retries, poor rollback safety | Alerting/dashboard assumptions, log parsers, startup validation & fail-fast behavior | `code-engineering` (`review-rubrics.md`), `code-security-audit` (`configuration-hardening.md`) |
| **D8** | Infrastructure, Containers & CI/CD | Triggered: `infra-docker`, `ci-workflow`, `shell-script` | Unpinned base image tags, root `USER`, poor layer caching, missing `.dockerignore`, unisolated Compose networks, missing healthchecks, overly broad `GITHUB_TOKEN` permissions, unpinned action SHAs, CI `paths:` blind spots | Image build context, port/volume exposure, workflow triggers on PR/stacked branches, matrix OS coverage | `code-infra-docker` (`dockerfile-best-practices.md`, `compose-and-topology.md`), `code-engineering` (`audit_ci_test_coverage.sh`), `shell-scripting` |
| **D9** | Frontend, UX & Accessibility | Triggered: `frontend-ui` | WCAG 2.1 AA violations (contrast, semantics, labels), broken keyboard/focus management, invalid ARIA, state/effect render loops, bundle bloat, unhandled loading/error/empty UI states | Shared component consumers, CSS cascade/layout shifts, responsive breakpoints | `code-engineering` (`accessibility-wcag.md`, `frontend-performance.md`) |
| **D10** | Maintainability, Conventions & Hygiene | Always | Leftover debug/test artifacts (`console.log`, `breakpoint()`, `set -x`, `HACK`/`WIP`), repo convention violations, duplicated helpers, excessive nesting/complexity, misleading comments, doc/changelog drift | Existing repo helpers that should be reused, `AGENTS.md` / style rules, `CHANGELOG.md` impact | `code-engineering` (`code-smells-and-complexity.md`), `changelog`, `shell-scripting` |
| **D11** | Dependencies & Supply Chain | Triggered: `dependencies-lockfile` | Unpinned ranges, lockfile drift/missing checksums, unvetted transitive dependencies, incompatible licenses, known CVEs, phantom/active Dependabot alerts | Runtime compatibility, duplicate major versions, build/install scripts | `github` (`dependabot.md`, `audit_repo_alerts.py`) |
| **D12** | Diff Integrity & Merge Semantics | Always | Merge conflict markers, blob-hash-identical noise files, self-reverting refactors, same-path both-sides additions, semantic base drift (base helper signature changed), merge-regression whitespace/newlines, stacked-base merged/closed status | `baseRefName` vs default branch delta, commit history across `base..head` | `code-engineering` (`premise-and-diff-scrutiny.md`), `git-expert` (`branch_base_check.sh`, `audit_repo_branches.py`), `github` (`stacked-epic-prs.md`) |

---

## Surface-Tag Escalation Rule

When Phase 1 (`@scripts/review_snapshot.py`) flags any domain as activated, that domain MUST be audited as `PASS`, `FINDING (n)`, or `GAP (<reason>)` — marking an activated domain `N/A` requires a concrete false-positive explanation (e.g., `"Matched regex inside documentation code example only"`).
