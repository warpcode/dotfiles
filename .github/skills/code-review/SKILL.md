---
name: code-review
description: >
  Invocable 8-stage phase-gated code review workflow ensuring maximum coverage
  across local diffs, commits, branches, stacked/epic PRs, and formal GitHub PR
  reviews. Use when asked for "/code-review", "code review", "review this PR",
  "review my diff", "full coverage review", or "audit this branch".
user-invocable: true
argument-hint: "[PR #N | owner/repo#N | branch [base] | commit | local diff] [--mode quick|standard|full]"
---

# Code Review

Phase-gated, full-coverage code review workflow (Phases 0–7). Read-only by default: never modify workspace files, switch branches in the primary tree, or mutate GitHub state without explicit user approval.

## Intent Routing Hub (1-Hop)

| Task / Intent | Workflow | References, Templates & Scripts |
|---|---|---|
| Full-coverage review (local diff, commit, branch, or PR) | `@workflows/full-coverage-review.md` | `@references/coverage-matrix.md`, `@references/review-modes.md`, `@references/severity-and-disposition.md`, `@templates/full-review-report.md`, `@scripts/review_snapshot.py`, `@scripts/check_coverage_ledger.py` |
| GitHub PR thread reconciliation, anchor verification & gated submission | `@workflows/pr-review-submission.md` | `@references/severity-and-disposition.md`, `@templates/full-review-report.md`, `@scripts/check_coverage_ledger.py` |

## 8-Stage Pipeline

| Phase | Gate Name | Exit Gate |
|---|---|---|
| **0** | Intake, Target Lock & Mode Gate | Exact target (`repo`, `base`, `head`, `sha`, `mode`) locked; primary tree read-only |
| **1** | Deterministic Snapshot & Pre-Diff Integrity | Snapshot JSON captured; real changed-file set confirmed; domains & `gaps[]` logged |
| **2** | Premise, Intent & Requirements Gate | Premise verdict (`VALID \| PARTIAL \| SUPERSEDED \| INVALID`) + AC traceability |
| **3** | Multi-Lens Technical Audit (D1–D12) | Every domain D1–D12 recorded as `PASS \| FINDING (n) \| N/A (<reason>) \| GAP (<reason>)` |
| **4** | Dynamic Verification (Tests, Mutation, CI) | Commands, exit codes, mutation/CI verdicts, and any unverified `GAP` recorded |
| **5** | Prior Feedback & Thread Reconciliation | GraphQL thread ledger reconciled (`N/A` for first-pass local diffs) |
| **6** | Adversarial Self-Audit & Ledger Verification | Citations verified; `@scripts/check_coverage_ledger.py --strict` exits `0` |
| **7** | Disposition & Gated Action | Verdict emitted; GitHub mutations gated on explicit user approval |

## Core Invariants

1. **Read-only primary tree**: Execute tests/mutations strictly in isolated worktrees, never in the primary checkout or raw bundle `head/` copies.
2. **Zero silent omissions**: All 12 domains (`D1`–`D12`) must appear in the report ledger with status and rationale for every `N/A` or `GAP`.
3. **Blast-radius inspection**: Audit callers, callees, sibling implementations, and emptied-file references beyond the changed diff hunks.
4. **Dynamic `baseRefName`**: Resolve mainline, `epic/<id>-<slug>`, or stacked parent branches explicitly; never hardcode `main`/`master`.
5. **No base-branch update requests**: Never ask an author or bot to rebase, merge, or update their branch with base during review.
6. **Gated external mutations**: Present the validated findings, anchors, and payload preview and obtain explicit approval before posting reviews or resolving threads.

## Black-Box Verification Scripts (`<skill-dir>/scripts/`)

Run scripts directly with `--help` or `--self-test` without reading source code:

| Script | Invocation | Purpose | Run When | Output Schema |
|---|---|---|---|---|
| `@scripts/review_snapshot.py` | `python3 <skill-dir>/scripts/review_snapshot.py [--repo-dir <dir>] [--local \| --base <ref> [--head <ref>] \| --commit <sha> \| --diff-file <path>] [--mode quick\|standard\|full] [--out <dir>] [--json \| --markdown] [--self-test]` | Parse diff, classify surface tags & activated D1–D12 domains, detect debug/conflict/secret artifacts, check emptied/test-only diffs, run git blob/same-path/self-revert checks, recommend mode, and report explicit `gaps[]` | Phase 1 of every code review before judging hunks | JSON `{target, summary, mode_recommendation, escalation_reasons, activated_domains, files, artifact_hits, emptied_or_shrunk, git_checks, gaps}` (or compact summary when `--out` is set) (exit `0` ok / `1` input or git error) |
| `@scripts/check_coverage_ledger.py` | `python3 <skill-dir>/scripts/check_coverage_ledger.py [--input <report.md>] [--json] [--strict] [--self-test]` | Validate D1–D12 ledger completeness, `N/A`/`GAP` rationales, verdict-to-finding policy consistency, severity count parity, `path:line` citation format, and strict neutral-tone rules | Phase 6 before emitting or submitting any review report | JSON `{ok, verdict, summary_counts, actual_counts, domains_found, domains_missing, invalid_statuses, finding_errors, policy_errors, warnings}` (exit `0` pass / `1` usage or IO error / `2` validation failure) |

## Composed Knowledge Centres

Load domain references on demand rather than duplicating rules here: `code-engineering`, `code-security-audit`, `code-infra-docker`, `github`, `git-expert`, `changelog`, `jira`.
