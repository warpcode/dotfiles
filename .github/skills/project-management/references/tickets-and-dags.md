# Work Hierarchy, Vertical Slicing & Dependency DAGs

Guide for decomposing epics/RFCs/PRDs into vertically sliced tickets (`<= 3.0 pt`), modeling acyclic dependency DAGs, computing ready frontiers and critical paths, and mapping DAGs to branch topologies.

---

## 1. Vertical Slicing & 3-Factor Sizing

Horizontal layering ("all DB -> all API -> all UI") delays integration and creates artificial serialization. Every Story or Task must cut vertically through all required layers to deliver one thin, independently testable behavior.

| Complexity | Effort | Uncertainty | Points | Guideline |
|---|---|---|---|---|
| Low | Small | Low | **0.5 pt** | Trivial config or isolated single-test fix. |
| Low–Med | Small–Med | Low | **1.0 pt** | Standard single-PR vertical slice. |
| Medium | Medium | Low–Med | **2.0 pt** | Multi-file vertical slice with unit tests. |
| Med–High | Med–High | Low | **3.0 pt** | Maximum permissible size for an isolated ticket. |
| **Any** | **Large** | **High** | **>= 5.0 pt** | **Too large**: split into a Spike (`ADR`/`DT`) + smaller slices before execution. |

---

## 2. Work Hierarchy vs. Dependency Edges

```text
Initiative / Epic
├── Sub-Issue / Story A (<= 3.0 pt)
│   ├── Task A.1 (0.5–1.0 pt, optional)
│   └── Task A.2
└── Sub-Issue / Story B
```

| Canonical Level | GitHub Issues | Jira | Linear / Other | Local `docs/plans/` (Optional) |
|---|---|---|---|---|
| **Initiative / Epic** | Parent tracking issue (`epic` label) + native sub-issues | `Epic` (`parent` on children) | Project / Parent Issue | `SPEC.md` (`G-*`, `M-*`) |
| **Sub-Issue / Story** | Native sub-issue linked to parent Epic | `Story` / `Task` (`parent = EPIC-KEY`) | Sub-issue | `REQ-*` / `TSK-*` |
| **Task** | Child sub-issue when a story splits across PRs | `Sub-task` (`parent = STORY-KEY`) | Sub-task | `TSK-*` |

**Hierarchy vs. Dependency Invariant**: Containment (`Parent` / `Sub-issue`) expresses scope aggregation. Execution ordering is expressed exclusively by dependency edges (`Depends on` / `Blocked by`, or Jira `Blocks` / `is blocked by`). Never overload parent-child links to encode execution order.

---

## 3. Topological Readiness, Critical Path & Cycle Hygiene

- **Ready Frontier**: Open node whose upstream `Depends on` / `Blocked by` targets are **all `DONE`** (merged into target base, not merely drafted).
- **Blocked Chain**: Open node with >=1 incomplete upstream dependency (`OPEN`, `IN_PROGRESS`, or `BLOCKED`).
- **Critical Path**: Longest weighted chain (by points or serial depth) of unresolved edges from an open frontier node to epic exit.

### Cycle & Blocker Invariants
Run `@scripts/validate_dag.py` to enforce acyclicity (Kahn's algorithm) and compute `ready_frontier`, `blocked`, and `critical_path`:
- Reject self-loops (`A -> A`), mutual cycles (`A <-> B` -> extract shared contract `C`), and transitive cycles (`A -> B -> C -> A`).
- Never leave an active node blocked on a `Closed (Not Planned)` / `Won't Do` upstream — remove the edge, re-scope, or close downstream.

---

## 4. Strict Acceptance Criteria & Traceability

Every Story/Task requires >=1 **Happy Path** and >=1 **Failure / Edge Case** criterion:
- **Given** [concrete initial state or fixture],
- **When** [exact method, API call, or CLI command runs],
- **Then** [deterministic observable outcome: exit code, JSON payload, persisted state, or error].

Link commits and PRs using the repository's convention: GitHub (`Closes #N`, `Refs #N`), Jira (`PROJ-123`), or optional local spec trailer (`Plan: <slug>:<TSK-xxx>`).

---

## 5. Mapping DAG Structure to Branch & PR Topology

| DAG Shape | Recommended Strategy | Branch & PR Rules |
|---|---|---|
| **Wide / Independent Frontier** | **Trunk Streaming** (or flat `epic/<id>` fan-out) | Branch each ready slice directly from default branch (or `epic/<id>`). |
| **Serial Chains (`A -> B -> C`)** | **Stacked Branches** | Branch `B` from `A`; set `B`'s PR base to `A` until `A` merges, then retarget `B` and rebase `--onto`. |
| **Multi-Slice Epic Integration** | **Epic-Tree (`epic/<id>`)** | Independent children branch/PR into `epic/<id>`; dependent children stack on upstream. Merge `epic/<id>` to default branch when exit criteria pass. |

For branch creation, conflict sync, and PR retargeting mechanics, load `git-expert` and `github`.
