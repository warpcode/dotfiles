# Safe Refactoring & Dead-Code Purge Workflow

Portable procedure for restructuring modules, auditing complexity smells, and safely deleting dead or emptied files without breaking static or dynamic callers.

---

## 1. Map Boundaries & Smells

1. Inspect module boundaries and coupling using `@references/clean-layers-and-solid.md`, `@references/code-smells-and-complexity.md`, and `@references/design-patterns.md` (plus `@references/routing-and-controllers.md` and `@references/api-contracts-openapi.md` when HTTP routes/APIs are touched).
2. Capture topology in `@templates/architecture-topology-report.md` before modifying broad module boundaries.

---

## 2. Audit Static & Dynamic References Before Deletion

Apply `@references/dead-code-and-refactoring.md` before deleting any symbol or file:
1. **Static discovery**: Search the workspace (`rg`/`grep`) for the filename, relative path, and exported symbol names.
2. **Dynamic discovery**: Inspect shell init globs, CI workflows (`.github/workflows/`), `bin/`/`scripts/` wrappers, package manifests, and dynamic dispatch (`call_user_func`, DIC/plugin loaders).
3. Classify each candidate `Keep` or `Delete` with technical rationale.

---

## 3. Refactor & Re-Verify

1. Refactor in small, behavior-preserving steps (keep tests green before and after).
2. Remove dead code or emptied files cleanly and run the full test and lint suite to confirm zero broken imports or missing file references.
