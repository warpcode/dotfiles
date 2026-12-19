# Decomposing Epics, Tickets & Dependency DAGs Workflow

Portable single-agent procedure for breaking down specs, RFCs, PRDs, or epics into vertically sliced tickets (`<= 3.0 pt`) with validated acyclic dependency DAGs.

---

## 1. Ingest & Slice Vertically

1. Extract goals (`G-*`), non-goals (`NG-*`), requirements (`REQ-*`), and active architectural invariants (`ADR-*`) from the source epic, PRD, RFC, or optional `SPEC.md`.
2. Slice vertically (`@references/tickets-and-dags.md`): every Story (`@templates/story.md`, `1.0–3.0 pt`) or Task (`@templates/task.md`, `0.5–1.0 pt`) delivers one end-to-end testable capability with explicit `Target Files`. Split any `>= 5.0 pt` item into a spike + smaller slices.
3. Author `>= 1` Happy Path and `>= 1` Failure/Edge Case Given/When/Then criterion per ticket.

---

## 2. Wire & Validate the Dependency DAG

1. Separate **parent containment** (`Epic -> Story -> Task`) from **execution edges** (`Depends on` / `Blocked by`).
2. Run `<skill-dir>/scripts/validate_dag.py` on the ticket graph JSON to verify acyclicity and compute `ready_frontier`, `blocked`, and `critical_path`:
   ```bash
   python3 <skill-dir>/scripts/validate_dag.py --input <tickets.json> --json
   ```
3. Resolve any reported cycles (extract thin shared contract `C`), missing dependency IDs (`gaps[]`), or `> 3.0 pt` warnings before proceeding.
4. Map the validated DAG to a branch strategy (`Trunk Streaming`, `Stacked Branches`, or `Epic-Tree`) per `@references/tickets-and-dags.md` §5.

---

## 3. Dry-Run Preview & Provision

1. Present a dry-run table (`ID/Key | Type | Title | Parent | Depends On | Points | Target Files | Frontier Status`) and obtain explicit user approval before mutating any external tracker.
2. Once approved, export/provision via the repository's adapter (`github` for GitHub Issues/Sub-Issues, external Jira CLI/export for Jira writes since this repo's Jira skill is strictly read-only inspection/lookup, or `SPEC.md` when using `docs/plans/`).
