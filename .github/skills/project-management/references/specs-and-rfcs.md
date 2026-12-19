# Specifications, RFCs, EARS & Governance Reference

Declarative schema and quality standards for engineering plans (`docs/plans/`), PRDs, RFCs, Change Impact Analysis, and retrospective documentation.

---

## 1. Documentation Boundaries (The Rollback Test)

Apply the **Rollback Test** to decide whether an artifact belongs in git or in an external tracker:
> *"If I rolled back our application code by 6 months to fix a massive bug, should this document roll back with it?"*

| Boundary | Storage | Content | Lifecycle |
|---|---|---|---|
| **In-Repo (`docs/`)** | Git (`docs/adr/`, `docs/architecture/`, `docs/runbooks/`, `docs/plans/`) | Technical Design Specs (RFCs), ADRs, system architecture, runbooks, API contracts | Version-controlled with code; evolves or reverts with commits |
| **External Trackers** | GitHub Issues, Jira, Linear, Confluence, Notion | Business PRDs, user stories, customer research, sprint backlogs, release roadmaps | Living product collaboration; priority shifts without git commits |
| **Issue-First Repos** | External tracker epic | Authoritative plan of record (`docs/plans/` is optional; durable choices still live in `docs/adr/`) | Tracked directly via epics, sub-issues, and ADRs |

### Directory Layout & Naming
- **Technical Plans (`docs/plans/`)**: Prefix `YYYY-MM-DD-<kebab-slug>.md` (2–5 words). Use a folder (`YYYY-MM-DD-<slug>/SPEC.md` + `DECISIONS.md` + `REVISIONS.md`) only when child sub-features or standalone assets exist. Never delete finished plans; mark status `Draft`, `Active`, `Done`, `Abandoned`, or `Superseded` in `docs/plans/README.md` (`| Plan | Status | Summary |`).
- **Architecture Decisions (`docs/adr/`)**: Sequential 4-digit zero-padded `NNNN-<slug>.md` (outlives feature plans). Indexed in `docs/adr/README.md` (`| ADR | Status | Date | Title |`).

---

## 2. Item IDs, EARS Syntax & MoSCoW

| Kind | Meaning | Scope |
|---|---|---|
| `G-*` | Goal with measurable success metric | `SPEC.md` or Epic |
| `NG-*` | Non-Goal (explicit negative boundary) | `SPEC.md` or Epic |
| `REQ-*` | Requirement (`EARS` statement + Given/When/Then AC + priority) | `SPEC.md` or Issue |
| `RSK-*` | Risk (likelihood, impact, mitigation, owner) | `SPEC.md` or Epic |
| `ASM-*` | Assumption (validation path + if-false impact) | `SPEC.md` or Epic |
| `Q-*` | Open question (blocking or non-blocking) | `SPEC.md` or Epic |
| `M-*` | Milestone (deliverables + exit criteria) | `SPEC.md` or Milestone |
| `TSK-*` | Context-free task (`<= 3.0 pt`, target files + evidence) | `SPEC.md` or Sub-Issue |
| `ADR-NNNN` | Architecture decision (`Proposed` \| `Accepted` \| `Superseded by ADR-xxxx` \| `Deprecated` \| `Rejected`) | `docs/adr/` |
| `DT-*` | Deterministic IF/ELSE decision tree | `DECISIONS.md` / `SPEC.md` |
| `REJ-*` | Rejected proposal (conflicts with IDs + rationale) | `DECISIONS.md` / `SPEC.md` |

IDs are zero-padded (`REQ-001`), immutable, and never reused. `Depends On` may only link active `Accepted`/`Done` items without cycles.

### EARS Requirements Syntax (RFC 2119)
| Pattern | Template | Example |
|---|---|---|
| **Ubiquitous** | `The <component> SHALL <behavior>.` | The daemon SHALL log all requests in JSON. |
| **Event-Driven** | `WHEN <trigger>, the <component> SHALL <response>.` | WHEN a token expires, the client SHALL refresh credentials. |
| **State-Driven** | `WHILE <in state>, the <component> SHALL <behavior>.` | WHILE connected to battery, the service SHALL poll every 60s. |
| **Fault / Guardrail** | `IF <fault>, THEN the <component> SHALL <action>.` | IF payload exceeds 10 MB, THEN the server SHALL reject with 413. |

**MoSCoW**: `[P0 / Must Have]` (milestone-gating), `[P1 / Should Have]` (high-value), `[P2 / Could Have]` (cut first), `[Won't Have]` (record as `NG-*`).

---

## 3. Change Impact Analysis & Retrospective Extraction

Evaluate any scope change or architectural pivot against six gates:
1. **Premise**: Which `G-*` or `REQ-*` gap does it close? (None = scope creep.)
2. **Contradictions**: Conflicts with active `NG-*`, `REJ-*`, or `ADR-*`?
3. **Prior Art**: Previously rejected (`REJ-*` / ADR *Rejected*)? Reopening needs new evidence.
4. **Blast Radius**: All transitive `Depends On` dependents.
5. **Alternatives & Pre-Mortem**: Cheapest alternative, "do nothing" baseline, primary failure mode.
6. **Reversibility**: Two-way door vs. one-way door (one-way doors require an `ADR-*`).

Record approved changes by adding sequential IDs, marking affected dependents `Needs Review`, and appending `REVISIONS.md`; record rejections as `REJ-*`.

### Retrospective Context Extraction
When capturing existing work retrospectively, cite exact `Source:` provenance (`jira://KEY-123`, `gh://owner/repo#45`, commit SHA), mark items `Accepted (Retrospective)`, and record missing details as `Q-*` or `ASM-*`:
- Epics/READMEs -> Charter, `G-*`; "Won't do"/limitations -> `NG-*`; stories/specs -> `REQ-*`; design docs/PR discussions -> `ADR-*`; closed unmerged PRs -> `REJ-*`; releases/tags -> `M-*`; open tickets/TODOs -> `TSK-*`/`Q-*`; incidents -> `RSK-*`.
