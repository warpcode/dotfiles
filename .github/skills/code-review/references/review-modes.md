# Review Modes & Risk Escalation

Controls audit depth while preserving the zero-silent-omission guarantee across all 12 domains (`D1`–`D12`).

---

## Mode Profiles

| Mode | Intended Scope | Phase 1 Snapshot | Phase 2 Premise | Phase 3 Domains | Phase 4 Dynamic Verification | Phase 6 Ledger Gate |
|---|---|---|---|---|---|---|
| **`quick`** | Tiny, low-risk changes (docs, typos, comments, trivial <=30 LOC non-logic tweaks) | Full snapshot + artifact scan | Premise sanity check | Audit changed hunks + obvious D1/D10/D12; mark unaffected domains `N/A (<reason>)` | Existing fast lint/syntax check (or `GAP` if skipped) | Mandatory (`--strict`) |
| **`standard`** *(default)* | Normal feature, bugfix, or refactor changes without high-risk surfaces | Full snapshot + git checks | Full premise + AC trace | Audit all activated domains + direct callers/callees | Relevant test/lint suite in isolated worktree + CI check on new tests | Mandatory (`--strict`) |
| **`full`** | Large, risky, security/auth/DB/infra/API, or pre-release reviews (and any auto-escalated diff) | Full snapshot + git checks + branch lineage | Full premise + AC trace + shipped-dependency check | Deep audit across all activated domains + full blast radius + cross-KC references | Whole-package tests + mutation proof on test-only/weak diffs + CI discovery + runtime/benchmark probes as applicable | Mandatory (`--strict`) |

---

## Mandatory Auto-Escalation to `full`

Regardless of a requested `--mode quick` or `--mode standard`, escalate automatically to **`full`** whenever `@scripts/review_snapshot.py` reports any of the following triggers:

| Trigger | Reason |
|---|---|
| `security-sensitive`, `auth`, or `config-secrets` | Security/trust-boundary regressions carry disproportionate blast radius |
| `db-migration` | Schema/lock/cascade errors risk downtime or irreversible data loss |
| `infra-docker` or `ci-workflow` | Container exposure, privilege escalation, or CI blind spots affect every build |
| `api-contract` | Breaking external/internal schemas impact downstream callers |
| `dependencies-lockfile` | Supply-chain, CVE, and lockfile drift risks |
| `test_only_diff` | Passing tests alone prove nothing; mutation proof is required |
| `emptied_or_shrunk` | High risk of dead references, accidental deletion, or incomplete refactor |
| `loc_added + loc_removed > 300` | Large diff size defeats shallow skimming |
| `real_changed_files > 10` | Wide surface area raises cross-file regression risk |

When auto-escalating, record the triggered reasons in `## Review Summary` (`Mode: full (escalated from <requested>: <reasons>)`).

---

## Non-Negotiable Floor (All Modes)

Even in `quick` mode:
1. Phase 0 target lock and read-only guard MUST run.
2. Phase 1 `@scripts/review_snapshot.py` MUST run before judging code.
3. All 12 rows (`D1`–`D12`) MUST appear in the coverage ledger.
4. Phase 6 `@scripts/check_coverage_ledger.py --strict` MUST exit `0`.
5. Phase 7 disposition rules (`REQUEST_CHANGES` on any valid finding; explicit approval before GitHub mutation) apply identically.
