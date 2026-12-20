---
name: code-engineering
description: >
  Unified software engineering, architecture, database, TDD, performance, and
  code review knowledge centre. Use when reviewing local diffs, branches, or
  PRs for correctness and test/mutation coverage; designing modules, SOLID
  layers, GoF patterns, OpenAPI contracts, WCAG accessibility, or auditing dead
  code; modeling database schemas, ORMs, ERDs, or zero-downtime migrations;
  writing TDD/regression tests; or diagnosing N+1 queries, caching, and
  benchmarks.
disable-slash-command: true
---

# Code Engineering Knowledge Centre

Software architecture, database design, TDD, performance optimization, and platform-agnostic code review. For security vulnerability audits, load `code-security-audit`; for Docker/Compose, load `code-infra-docker`.

## Intent Routing Hub (1-Hop)

| Task / Intent | Workflow | References & Templates |
|---|---|---|
| Review local diff, branch, or PR (rubric, premise, tests/CI) | `@workflows/code-review.md` | `@references/review-rubrics.md`, `@references/premise-and-diff-scrutiny.md`, `@references/test-and-mutation-verification.md`, `@templates/review-finding.md` |
| Fix bug with regression-first TDD or evaluate test quality | `@workflows/bug-regression.md` | `@references/test-taxonomy.md`, `@references/test-smells.md` |
| Map topology, SOLID, GoF, WCAG, OpenAPI, or purge dead code | `@workflows/refactor-and-dead-code.md` | `@references/clean-layers-and-solid.md`, `@references/design-patterns.md`, `@references/code-smells-and-complexity.md`, `@references/dead-code-and-refactoring.md`, `@references/routing-and-controllers.md`, `@references/api-contracts-openapi.md`, `@references/accessibility-wcag.md`, `@templates/architecture-topology-report.md` |
| Model schemas/ERDs, inspect ORMs, or review migrations | — | `@references/orm-patterns.md`, `@references/erd-generation.md`, `@references/migration-hygiene.md`, `@templates/schema-erd-report.md` |
| Diagnose N+1 queries, caching, complexity, frontend assets, or verify benchmarks | `@workflows/benchmark-verification.md` | `@references/database-bottlenecks.md`, `@references/caching-strategies.md`, `@references/algorithmic-complexity.md`, `@references/frontend-performance.md`, `@templates/performance-audit-report.md` |

## Black-Box Verification Scripts (`<skill-dir>/scripts/`)

| Script | Invocation | Purpose | Run When | Output Schema |
|---|---|---|---|---|
| `@scripts/apply_mutation.py` | `python3 <skill-dir>/scripts/apply_mutation.py [--check] --root <dir> <spec.json>` | Validate or apply a JSON mutation spec to target source | Pre-validating `old`/`new` mutation specs before `mutation_check.sh` | Text `FOUND <n>x` or `APPLIED <path>` (exit `0` ok, `1` pattern missing, `2` bad spec/path, `3` write error) |
| `@scripts/mutation_check.sh` | `bash <skill-dir>/scripts/mutation_check.sh --pr <n> --spec <mutations.json> --test-cmd "<cmd>"` | Run whole-package tests against mutated head vs base worktrees | Proving test-only diffs or assertions actually catch branch mutations | Markdown table + verdict `KILLED` \| `SURVIVED` \| `PRE-EXISTING` (exit `0` all killed, `1` survived, `2` error) |
| `@scripts/audit_ci_test_coverage.sh` | `bash <skill-dir>/scripts/audit_ci_test_coverage.sh [--repo <owner/repo>] [--ref <ref> \| --local] [path ...]` | Compare test files against CI workflow discovery & `paths:` filters | Verifying "all tests pass" claims against actual CI workflows | Text report listing detected tests, workflow references, and `paths:` warnings (exit `0`/`1`) |

## Cross-Skill Boundaries

- **Security audits & socket probes**: `code-security-audit` | **Docker & Compose**: `code-infra-docker`
- **Full-coverage 8-stage diff/branch/PR review**: `code-review` | **GitHub PR bundles, anchors & submission**: `github`
