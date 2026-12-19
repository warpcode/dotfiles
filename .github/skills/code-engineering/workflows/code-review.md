# Code & Diff Review Workflow

Portable, VCS-agnostic checklist for reviewing uncommitted diffs, branch comparisons, or pull requests without mutating workspace files.

---

## 1. Scope & Context Gathering (Read-Only)

1. Determine the exact comparison target:
   - **Working tree / commit**: inspect `git diff` / `git show <sha>`.
   - **Branch comparison**: diff against the explicit parent base (`origin/<default>`, `epic/<id>-<slug>`, or stacked parent — never assume `main`/`master` if a stacked base applies).
   - **Pull Request**: use `github` (`pr_audit_bundle.sh`) if reviewing a GitHub PR; treat Jira/GitHub issue links as optional enrichment, never a gating prerequisite.
2. Never modify workspace files, switch branches in the primary tree, or ask authors to rebase/merge base during review.

---

## 2. Systematic Rubric & Integrity Audit

Evaluate changes in the 10-tier defect priority order (`@references/review-rubrics.md`) and `@references/premise-and-diff-scrutiny.md`:

1. **Premise & Diff Integrity**: Verify the stated problem exists, check for leftover debug artifacts, self-reverting refactors, blob-hash equivalence against base, and same-path both-sides additions.
2. **Correctness & Edge Cases**: Check null/empty handling, error propagation, concurrency/races, and resource cleanup.
3. **Architecture & Dead Code**: Check SOLID boundaries (`@references/clean-layers-and-solid.md`), complexity smells, OpenAPI drift, and emptied-file references (`@workflows/refactor-and-dead-code.md`).
4. **Database & Migrations**: Check schema/ORM changes (`@references/orm-patterns.md`), index/lock risks, and foreign-key cascades (`@references/migration-hygiene.md`).
5. **Performance**: Check N+1 loops, unindexed queries, cache stampedes (`@references/caching-strategies.md`), and reproduce any claimed speedup (`@workflows/benchmark-verification.md`).
6. **Security Triage**: Load `code-security-audit` whenever reviewing auth, injection, deserialization, SSRF, headers, or socket exposure.

---

## 3. Test, Mutation & CI Coverage Verification

Apply `@references/test-and-mutation-verification.md`:
- On test-only diffs or weak assertions, verify branches are actually covered via `@scripts/apply_mutation.py --check` + `@scripts/mutation_check.sh`.
- When verifying "all tests pass" claims, run `@scripts/audit_ci_test_coverage.sh` (pass `--local` for working-tree checks).

---

## 4. Finding Output Contract

Emit strictly neutral, fact-based findings using `@templates/review-finding.md` (`Severity: High | Medium | Low`, `Location` with exact `file:line`, `Description`, `Impact`, `Proposed Solution`), or state zero findings concisely.
