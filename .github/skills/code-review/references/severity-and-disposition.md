# Severity Calibration, Evidence & Disposition Policy

Rules for calibrating findings, scrubbing false positives, enforcing neutral tone, and choosing the correct review verdict.

---

## 1. Severity Levels

| Severity | Definition | Examples |
|---|---|---|
| **High** | Security exposure, data loss/corruption, broken core functionality, crash/panic, irreversible migration lock/cascade, failing build/CI, unresolved merge conflict, or invalid/superseded PR premise | SQL/OS injection, missing authz check, race corrupting persisted state, `ON DELETE CASCADE` on unindexed hot table, leaked private key, broken public API contract |
| **Medium** | Concrete bug on non-primary/edge paths, resource leak, N+1 or bounded scalability flaw, missing test coverage for newly changed behavior (`SURVIVED` mutation), CI `paths:` blind spot, unaddressed prior review finding, leftover debug artifact in production code | Unhandled empty input raising uncaught error, unclosed file descriptor on error path, missing rollback in migration, `console.log`/`set -x` in production, weak assertion hiding broken guard |
| **Low** | Maintainability, readability, convention, minor duplication, non-blocking doc/changelog drift, or localized dead code with low failure risk | Reimplementing an existing helper, misleading variable/comment, minor complexity smell, missing doc update for new flag |

**Calibration rule**: Assign severity strictly by **realistic impact and likelihood**, never by diff size or author identity. Do not inflate style issues to High or downgrade security/data bugs to Low.

---

## 2. Evidence & Adversarial False-Positive Scrub (Phase 6)

Every item in `## Findings` MUST pass all five checks before delivery:

1. **Exact location**: File path and concrete post-change line number (`path/to/file.ext:L123` or `:123`), verified directly against head content. For GitHub PR inline comments, confirm the line is a `+` line inside a diff hunk (`side: "RIGHT"`).
2. **Verified mechanism**: Describe *how* the failure occurs — exact input, call path, or invariant violated — not a vague concern.
3. **No speculation**: Claims that depend on uninspected external state, runtime config, or unrun tools belong in `## Verification Gaps & Open Questions`, NOT `## Findings`.
4. **Actionable fix**: Provide a concrete diff, code change, or remediation step.
5. **Deduplication**: Do not repeat the same root cause across multiple severities or duplicate an already-open PR review thread.

---

## 3. Neutral Tone Standard

- Write strictly neutral, direct, concise, fact-based technical prose.
- Omit conversational filler, praise, pleasantries, and rubber-stamp phrasing (`"LGTM"`, `"looks good to me"`, `"looks clean"`, `"great job"`, `"nice work"`, `"well done"`).
- Frame findings around the code and its behavior, never the author.
- `@scripts/check_coverage_ledger.py --strict` rejects prohibited filler phrases outside fenced code blocks.

---

## 4. Verdict & Event Selection Policy

| Verdict / Event | When Required | Body / Inline Rule |
|---|---|---|
| **`REQUEST_CHANGES`** | **Any** valid finding exists (including Low-only findings), any prior review thread remains unresolved, or merge conflicts remain unresolved | Include validated findings and/or open-thread references. Never downgrade to `COMMENT` to be polite. |
| **`APPROVE`** | Zero valid findings, zero unresolved prior threads, no merge conflicts, and no unacknowledged critical `GAP` | On GitHub PRs: **MUST use empty body (`--body ""`) and zero inline comments** (Silent Approvals Invariant). |
| **`COMMENT`** | Strictly for (a) self-authored PRs (GitHub returns HTTP 422 on `REQUEST_CHANGES`/`APPROVE`), or (b) explicit user request for a non-decision review comment | State the effective disposition plainly (e.g., `Effective disposition: REQUEST_CHANGES — self-authored PR`) when acting as a 422 workaround. |

### Bot-Authored PRs

All actionable findings on bot-authored PRs (including merge-conflict blockers) MUST be submitted as inline comments (`side: "RIGHT"`) alongside a brief neutral review body; bots ignore body-only findings.

### Critical `GAP` Rule

If a high-risk domain (e.g., `D3` Security, `D5` Migrations, or `D4` Tests/CI on a risky diff) remains `GAP` because verification could not run, do NOT emit an unqualified `APPROVE` — report the gap clearly and ask the user whether to resolve the gap or proceed with explicit acknowledgment.
