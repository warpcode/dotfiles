# Decompose and Validate Work

1. Load `@references/ticket-writing.md` and `@templates/ticket.md`.
2. Extract goals, explicit non-goals, requirements, constraints, and decisions.
3. Split work into independently testable vertical slices within the team's agreed capacity (`<= 3.0 pt` default; create a time-boxed spike for unresolved unknowns).
4. For every slice, write at least one happy-path and one edge/failure Given/When/Then acceptance criterion.
5. Separate parent/child containment from `depends_on` execution edges.
6. Build a ticket DAG JSON file (array or `{"tickets": [...]}`):

```json
{
  "tickets": [
    {"id": "101", "title": "Thin slice", "status": "OPEN", "points": 2.0,
     "depends_on": []}
  ]
}
```

7. Run `@scripts/validate_dag.py`:

```bash
python3 <skill-dir>/scripts/validate_dag.py --input <file> [--max-points 3.0] --json
```

8. Resolve every reported cycle, unknown dependency, Won't-Do blocker, sequencing breach, missing estimate/status warning, and oversized ticket.
9. Present the ready frontier, critical path, and proposed branch/PR strategy.
10. Preview all proposed tickets and obtain explicit approval before provisioning external tracker items.
