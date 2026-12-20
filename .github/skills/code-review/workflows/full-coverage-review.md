# Full-Coverage Code Review Workflow (Phases 0–7)

Deterministic, read-only, tool-agnostic 8-stage checklist for reviewing uncommitted diffs, commits, branch comparisons, stacked/epic PRs, and GitHub pull requests with zero silent omissions.

---

## Gather-First Contract

No judgment or finding may be written before Phase 1 produces an immutable snapshot:

| Fact Needed to Judge Safely | Retrieved By | Gap If Unavailable |
|---|---|---|
| Target identity (`repo`, `base`, `head`, `sha`, `mode`) | Phase 0 resolution / `github` PR metadata | Refuse bare PR number inference; record explicit gap |
| Real diff, surface tags, artifacts, blob/base integrity | `@scripts/review_snapshot.py` | Record each unexecuted git-history check in `gaps[]` |
| Existing PR review threads & resolution state | `github` `list_pull_request_review_threads.sh` | Mark Phase 5 `GAP` (never assume zero prior threads) |
| Optional requirement / acceptance criteria | `jira` / `github` issue or ADR lookup | Never block review on missing tracker links; record `N/A` |
| Test, mutation & CI discovery evidence | Isolated worktree suite + `code-engineering` scripts | Record unrun verification explicitly as `GAP` |

---

## Phase 0: Intake, Target Lock & Mode Gate

**Why**: Locking exact comparison boundaries and risk depth prevents reviewing the wrong base branch or under-auditing risky changes.

1. Resolve the exact target:
   - **GitHub PR (`#N`, URL, `<owner>/<repo>#N`)**: Confirm `<owner>/<repo>` explicitly (never infer from bare PR number) and query actual `baseRefName`, `headRefName`, and `headRefOid` dynamically (supports mainline, `epic/<id>-<slug>`, and stacked parent branches).
   - **Branch comparison**: Compare against the explicit parent base (`origin/<default>`, epic branch, or stacked parent). Never hardcode `main`/`master`.
   - **Commit / range / local diff**: Target `git show <sha>`, `<base>..<head>`, or working-tree `git diff`. If the tree is clean and no target is named, stop and ask for the target.
2. Load linked Jira tickets, GitHub issues, or ADRs as **optional enrichment** — never halt a diff or branch review for missing tracker links.
3. Enforce read-only mode: do not edit files, switch branches in the primary checkout, or stage commits.
4. Select depth (`quick`, `standard` default, or `full`) using `@references/review-modes.md`, applying mandatory auto-escalation to `full` whenever any trigger matches.

**Exit Gate**: Target identity (`repo`, `base`, `head`, `sha`, `mode`) is locked and read-only guard is active.

---

## Phase 1: Deterministic Snapshot & Pre-Diff Integrity Gather

**Why**: Gathering one consistent snapshot eliminates ad-hoc command chains, exposes base-identical noise, and activates the right domain lenses automatically.

1. Run `@scripts/review_snapshot.py` against the resolved target (use `--out <dir>` for large diffs so stdout stays compact):
   - Working tree: `python3 <skill-dir>/scripts/review_snapshot.py --local --json`
   - Branch/commit: `python3 <skill-dir>/scripts/review_snapshot.py --base <base> --head <head> --json` (or `--commit <sha>`)
   - Saved patch: `python3 <skill-dir>/scripts/review_snapshot.py --diff-file <patch> --json`
2. Inspect the snapshot JSON:
   - Record `real_changed_files`, `surface_tags`, `activated_domains`, `escalation_reasons`, `artifact_hits`, `emptied_or_shrunk`, `git_checks`, and `gaps[]`.
   - Escalate to `full` immediately if `mode_recommendation` is `full`.
3. For GitHub PRs or remote branches, also run the composed Knowledge Centre gatherers:
   - `github`: `pr_audit_bundle.sh --repo <owner/repo> --pr <n>` (and `list_pull_request_review_threads.sh` for Phase 5).
   - `git-expert`: `branch_base_check.sh --base <baseRefName> --head <head>` and `audit_repo_branches.py --repo <owner/repo> --fetch` to check stacked ancestry, sibling overlap, and superseded fixes.
   - When `baseRefName` is non-default, inspect the delta against the default branch as well as the incremental base, and verify whether the intermediate base PR is merged or closed unmerged.

**Exit Gate**: Snapshot captured; real changed-file set confirmed; domain lenses activated; unavailable checks explicitly listed in `gaps[]`.

---

## Phase 2: Premise, Intent & Requirements Gate

**Why**: Finding style nits in an invalid, superseded, or hallucinated change wastes review cycles and hides the primary defect.

1. Apply `code-engineering` (`premise-and-diff-scrutiny.md`):
   - **Premise validity**: Confirm the alleged defect or requirement actually exists in base code. Verify claimed formats, delimiters, and contracts against implementations and fixtures rather than descriptions alone.
   - **Supersession & overlap**: Check whether recent base commits or sibling branches already solved the problem.
   - **Utility & scope**: Confirm concrete value without speculative churn or unrequested scope creep.
   - **Self-reverting refactors & drift**: Cross-check `git_checks.self_reverting_paths` and confirm claimed new files/helpers exist at head.
2. Trace optional linked requirements (GitHub issue, Jira ticket, ADR, or spec) as an acceptance-criteria table (`MET | PARTIAL | UNMET | OUT_OF_SCOPE`).
3. **Dependency "shipped" check**: When an issue cites `depends on #N`, verify a merged commit or required symbol actually exists on the base branch — `CLOSED` status alone does not prove delivery.
4. Emit a premise verdict: `VALID | PARTIAL | SUPERSEDED | INVALID`. If `INVALID` or `SUPERSEDED`, document the primary finding/evidence, skip line-by-line cosmetic nits, and proceed to Phase 6.

**Exit Gate**: Premise verdict recorded and AC traceability table completed (or `N/A` when no tracker link exists).

---

## Phase 3: Multi-Lens Full-Coverage Technical Audit (D1–D12)

**Why**: Systematic domain traversal prevents tunnel vision and catches regressions outside the diff hunks.

1. Walk every domain `D1`–`D12` in `@references/coverage-matrix.md`.
2. For each changed file, inspect:
   - Every changed hunk **plus** surrounding function/module context.
   - **Blast radius outside the diff**: callers, callees, sibling implementations, exported interfaces/schemas, config loaders, and static/dynamic references to emptied or deleted files.
3. Load composed Knowledge Centres on demand when activated by `surface_tags`:
   - `code-engineering` (rubrics, SOLID, dead code, ORM/migrations, complexity, OpenAPI, WCAG, benchmarks).
   - `code-security-audit` (OWASP Top 10, injection, auth/authz/IDOR, secrets, headers, deserialization, socket binds).
   - `code-infra-docker` (Dockerfile hardening/caching, Compose networks, healthchecks, volumes).
   - `github` (Dependabot/supply chain triage, CI workflows).
   - `changelog` (changelog/provenance drift when releases or version files change).
4. Review every `artifact_hits` and `emptied_or_shrunk` entry from Phase 1.
5. Assign every domain an explicit ledger status: `PASS`, `FINDING (<count>)`, `N/A (<reason>)`, or `GAP (<reason>)`.

**Exit Gate**: All 12 domains (`D1`–`D12`) accounted for with concrete evidence or explicit rationale.

---

## Phase 4: Dynamic Verification (Tests, Mutation & CI Discovery)

**Why**: Static reading misses runtime regressions, broken assertions, and CI workflows that never discover new tests.

1. Run repository test/lint suites strictly inside isolated worktrees (`github` `review_worktree.sh exec`, `git-expert` `wt_test.sh`, or repo validator such as `./validate.sh`). Never execute tests inside raw bundle `head/` directories or mutate the primary tree.
2. On test changes or test-only diffs:
   - Check assertion strength, downstream shadowing, and test smells (`code-engineering` `test-and-mutation-verification.md`, `test-smells.md`).
   - Run whole-package mutation proof (`apply_mutation.py --check` followed by `mutation_check.sh` against head vs base) to distinguish `KILLED`, `SURVIVED`, and `PRE-EXISTING`. Never report an unapplied mutation pattern as a code gap.
3. When verifying "all tests pass" claims or new test files, run `code-engineering` `audit_ci_test_coverage.sh` (use `--local` for working-tree checks) to verify discovery commands and `paths:` filters.
4. When unauthenticated network listeners or claimed speedups exist, run `code-security-audit` `probe_tcp_bind.py --json` or `code-engineering` benchmark reproduction (`benchmark-verification.md`) in isolated worktrees.
5. Record every command, exit code, and result. If a check cannot run in the environment, log it as `GAP` with the exact reason — never default it to passing.

**Exit Gate**: Verification table populated with exact commands, exit codes, verdicts, and explicit `GAP`s.

---

## Phase 5: Prior Feedback & Thread Reconciliation

**Why**: Prevents duplicate review comments and guarantees prior unresolved issues are verified directly in head.

- For **GitHub PRs**: Execute Steps 1–2 of `@workflows/pr-review-submission.md` (reconcile `totalCount` vs fetched GraphQL `reviewThreads`, verify `FIXED_IN_HEAD` against head blobs, classify open/partial/superseded threads, deduplicate against Phase 2–4 findings).
- For **local diffs, commits, or first-pass branch reviews**: Record `N/A (no PR review threads apply)`.

**Exit Gate**: Thread ledger recorded (`resolve_ids[]`, `reply_items[]`, `new_findings[]`) or `N/A`.

---

## Phase 6: Adversarial Self-Audit, Calibration & Ledger Verification

**Why**: Eliminates hallucinated citations, false positives, inflated severities, and silently skipped domains.

1. Re-verify every finding's `path:line` citation and snippet directly against head file contents (and confirm `+` lines for PR inline comments).
2. Apply `@references/severity-and-disposition.md`:
   - Scrub speculative or unverified claims out of `Findings` and into `Verification Gaps & Open Questions`.
   - Calibrate severities (`High | Medium | Low`) strictly by concrete impact.
   - Strip all conversational filler and praise (`LGTM`, `looks clean`, `great job`).
3. Render the complete report using `@templates/full-review-report.md`.
4. Run the mechanical gate:
   ```bash
   python3 <skill-dir>/scripts/check_coverage_ledger.py --input <report.md> --strict --json
   ```
   Fix every reported error and re-run until exit code is `0` (`"ok": true`).

**Exit Gate**: Validated report matching `@templates/full-review-report.md` with `check_coverage_ledger.py --strict` returning exit `0`.

---

## Phase 7: Disposition & Gated Action

**Why**: Aligns the verdict strictly with policy and prevents accidental unapproved external mutations.

1. Determine verdict per `@references/severity-and-disposition.md`:
   - `REQUEST_CHANGES`: any valid finding (High, Medium, or Low), any unresolved prior thread, or unresolved merge conflict.
   - `APPROVE`: zero valid findings, zero unresolved threads, and no unacknowledged critical `GAP` (must use silent empty body `--body ""` and zero inline comments on GitHub).
   - `COMMENT`: only for self-authored PRs (HTTP 422 workaround) or explicit non-decision requests.
2. For **local / branch reviews**: Present the validated report directly.
3. For **GitHub PR reviews**: Follow Steps 3–5 of `@workflows/pr-review-submission.md` (head SHA preflight, anchor gate, `--validate-only` dry run, explicit user approval, then submission/resolution).
4. Never ask the PR author or bot to rebase, merge, or update their branch with base.

**Exit Gate**: Validated report emitted; any GitHub mutation executed only after explicit user approval.

---

## Anti-Rationalization (What Not to Skip)

- *"This diff is small; I can skip `review_snapshot.py`."* → Small diffs still hide conflict markers, leftover `set -x`/private keys, same-path base collisions, and risk triggers that require `full` mode. Run Phase 1 unconditionally.
- *"I read every changed hunk; callers don't matter."* → Contract breaks, dead references, and shadowed fallbacks live outside the hunk. Always inspect blast radius in Phase 3.
- *"CI is green, so the new tests cover the change."* → Green CI proves neither discovery (check `paths:` filters) nor assertion strength (run mutation proof). Complete Phase 4.
- *"It's only a Low finding, so I'll downgrade to `COMMENT` or `APPROVE`."* → Policy requires `REQUEST_CHANGES` on any valid finding; only self-authored PRs or explicit non-decision requests use `COMMENT`.
- *"Domain D5/D9 clearly doesn't apply, so I'll omit the row."* → Omitted rows are indistinguishable from forgotten checks. Log every domain as `N/A (<reason>)` or `GAP (<reason>)` and verify with `check_coverage_ledger.py`.
