# Authoring Specs, RFCs & PRDs Workflow

Portable single-agent procedure for drafting engineering specifications (`SPEC.md` / `tech-spec.md`) or PRDs and gating them with the Definition of Ready.

---

## 1. Place the Artifact (Rollback Test)

1. Apply the **Rollback Test** (`@references/specs-and-rfcs.md`):
   - Technical design specs / RFCs that evolve with code -> `docs/plans/YYYY-MM-DD-<slug>.md` (or `YYYY-MM-DD-<slug>/SPEC.md` + `DECISIONS.md` + `REVISIONS.md` if multi-feature).
   - Product PRDs / roadmaps -> `@templates/prd.md` in external tracker (or `docs/plans/` only if requested).
   - Issue-first initiatives -> external epic + `docs/adr/` for one-way doors (`docs/plans/` optional).
2. Check existing `docs/plans/README.md` and `docs/adr/README.md` first so active work is extended rather than duplicated.

---

## 2. Draft & Evaluate Change Impact

1. Use `@templates/SPEC.md` or `@templates/tech-spec.md` (or `@templates/prd.md`).
2. Define measurable **Goals (`G-*`)** and explicit **Non-Goals (`NG-*`)**.
3. Formulate **`REQ-*`** in EARS syntax (`SHALL` / `MUST`) with MoSCoW priority (`P0`/`P1`/`P2`) and Given/When/Then acceptance criteria.
4. Evaluate the **10-Dimension NFR Checklist** (Security, Privacy, Performance, Reliability, Observability, Compatibility/Rollback, Accessibility, Cross-platform, Docs, Testing).
5. Run the **6-Gate Change Impact Checklist** (`@references/specs-and-rfcs.md` §3) on any pivot or scope addition; record rejections as `REJ-*`.
6. Route any one-way architectural choice to `@workflows/author-adr.md`.

---

## 3. Definition of Ready Gate

Verify all 6 gates before decomposition:
- [ ] `>= 1` measurable `G-*` and `>= 1` explicit `NG-*` boundary.
- [ ] Every `REQ-*` traces to a `G-*`, uses EARS syntax, carries `P0`/`P1`/`P2`, and has Given/When/Then criteria.
- [ ] All 10 NFR dimensions evaluated.
- [ ] One-way doors have accepted `ADR-*` entries with runnable fitness functions; zero open blocking `Q-*`; unvalidated `ASM-*` have validation tasks.
- [ ] P0/P1 items decomposed into `<= 3.0 pt` context-free slices with `Target Files`.
- [ ] Dependency graph verified acyclic via `@scripts/validate_dag.py`; `docs/plans/README.md` updated if used.
