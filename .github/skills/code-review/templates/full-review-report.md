# Full-Coverage Code Review Report Template

Copy and fill every section verbatim so `@scripts/check_coverage_ledger.py --strict` can verify completeness. Replace placeholder values; never omit a section or a `D1`–`D12` row.

---

## Review Summary
- **Target**: `<PR #N / owner/repo#N / branch / commit / local diff>`
- **Base -> Head**: `<baseRef> -> <headRef> (<headSha>)`
- **Mode**: `<quick | standard | full>` *(note escalation reasons if auto-escalated)*
- **Verdict**: `<APPROVE | REQUEST_CHANGES | COMMENT>`
- **High**: 0 | **Medium**: 0 | **Low**: 0

## Premise & Requirements
- **Premise Verdict**: `<VALID | PARTIAL | SUPERSEDED | INVALID>` — <one-sentence evidence>
- **Linked Issue / Spec**: `<issue/ticket link or N/A (no tracker link provided)>`

| Criterion / Requirement | Status | Evidence |
|---|---|---|
| `<AC description or N/A>` | `<MET \| PARTIAL \| UNMET \| OUT_OF_SCOPE \| N/A>` | `<file:line or rationale>` |

## 12-Domain Coverage Ledger

| ID | Domain | Status | Evidence / Notes |
|---|---|---|---|
| D1 | Correctness, Logic & Edge Cases | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D2 | Concurrency, Async & Resource Lifecycle | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D3 | Security, Auth & Data Protection | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D4 | Architecture, Contracts & Blast Radius | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D5 | Data Layer, Persistence & Migrations | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D6 | Performance, Scalability & Complexity | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D7 | Reliability, Observability & Ops | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D8 | Infrastructure, Containers & CI/CD | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D9 | Frontend, UX & Accessibility | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D10 | Maintainability, Conventions & Hygiene | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D11 | Dependencies & Supply Chain | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<checked files/callers or rationale>` |
| D12 | Diff Integrity & Merge Semantics | `<PASS \| FINDING (n) \| N/A \| GAP>` | `<snapshot checks or rationale>` |

## Dynamic Verification Evidence

| Check | Command / Tool | Exit | Result |
|---|---|---|---|
| Snapshot | `review_snapshot.py ...` | `0` | `<summary of changed files, tags, artifacts, git checks>` |
| Tests / Lint | `<command or N/A>` | `<code \| N/A>` | `<summary or GAP reason>` |
| Mutation / CI Discovery | `<command or N/A>` | `<code \| N/A>` | `<KILLED/SURVIVED/PRE-EXISTING or N/A>` |

## Prior Thread Reconciliation

`N/A (no PR review threads apply).` *(or list totalCount vs fetched count and per-thread status table: `FIXED_IN_HEAD | STILL_OPEN | PARTIALLY_ADDRESSED | SUPERSEDED`)*

## Findings

No findings.

*(When findings exist, replace `No findings.` with one block per finding matching the counts in `## Review Summary`:)*

#### [Severity: High | Medium | Low] Brief Title
- **Location**: `path/to/file.ext:L123`
- **Domain**: D1
- **Description**: Exact diagnosis of the defect or invariant breach.
- **Impact**: Functional failure, security exposure, or regression risk.
- **Proposed Solution**: Concrete diff or remediation steps.

## Verification Gaps & Open Questions

None. *(or bullet list of every unverified check, missing context, or open question)*
