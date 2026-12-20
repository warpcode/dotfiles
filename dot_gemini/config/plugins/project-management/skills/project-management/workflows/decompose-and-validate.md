# Decompose and Validate Work

1. Extract goals, non-goals, requirements, constraints, and decisions.
2. Split work into vertical slices; keep each slice independently testable.
3. For every slice, write one happy-path and at least one edge/failure criterion.
4. Separate parent/child containment from `depends_on` execution edges.
5. Build JSON:

```json
{
  "tickets": [
    {"id": "101", "title": "Thin slice", "status": "OPEN", "points": 2,
     "depends_on": []}
  ]
}
```

6. Run `scripts/validate_dag.py --input <file> --json`.
7. Fix cycles, unknown dependencies, oversized tickets, and Won't Do blockers.
8. Present the ready frontier and proposed branch/PR strategy.
9. Preview and obtain approval before provisioning external tracker items.
