# Bug Regression (Red-Green-Refactor) Workflow

Portable single-agent procedure for reproducing and fixing defects with regression test coverage.

---

## 1. Isolate the Defect

1. Inspect the bug report, stack trace, and logs to identify exact inputs, preconditions, and boundary states.
2. Formulate a testable root-cause hypothesis before editing production code.

---

## 2. Write the Failing Regression Test (Red)

1. Select the lightest appropriate test tier (`@references/test-taxonomy.md`) and avoid anti-patterns (`@references/test-smells.md`).
2. Write a regression test asserting the expected correct behavior.
3. Run the test suite and confirm the new test **fails** with a message matching the reported defect (never trust a test you never watched fail).

---

## 3. Implement the Minimal Fix (Green)

1. Make targeted production changes fixing the root cause with minimal diff churn (no unrequested refactoring).
2. Preserve existing error messages, logging, and unrelated contracts.

---

## 4. Verify & Lock Regression

1. Run the new regression test and confirm it turns **green**.
2. Run the full relevant test suite and project validation checks to ensure zero regressions.
