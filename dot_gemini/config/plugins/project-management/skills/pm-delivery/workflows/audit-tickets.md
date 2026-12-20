# Audit Technical Tickets

1. Load `@references/ticket-auditing.md`.
2. Audit each ticket across outcome, scope/non-goals, testability, readiness, dependencies, slicing, sizing, traceability, risk, Definition of Done, and ground truth.
3. When auditing multiple linked tickets, export their dependency graph and run `python3 <skill-dir>/scripts/validate_dag.py --input <file> [--max-points <N>] --json` (`@scripts/validate_dag.py`) to catch cycles, unknown dependencies, oversized tickets, Won't-Do blockers, and sequencing breaches.
4. Return prioritized findings by severity (`High` / `Medium` / `Low`) with exact ticket/field, defect, impact, evidence, and exact fix.
5. Render `@templates/ticket-audit.md` and verify all readiness checklist items without defaulting unverified items to passing.
6. State `Ready`, `Ready with conditions` (naming the exact blocking condition/ticket), or `Not ready`.
7. Do not silently rewrite tickets during a review-only request.
