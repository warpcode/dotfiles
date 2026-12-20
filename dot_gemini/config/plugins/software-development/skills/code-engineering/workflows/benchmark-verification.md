# Benchmark Baseline & Speedup Verification Workflow

Portable procedure for reproducing claimed performance speedups and verifying baseline fidelity in isolated worktrees.

---

## 1. Verify Committed Benchmark Artifact

1. Confirm every benchmark or micro-test cited in the change (`Benchmark...`) is committed to the target head revision rather than existing only locally.
2. Confirm the benchmark inputs actually exercise the modified code path (`@references/algorithmic-complexity.md` / `@references/database-bottlenecks.md`) rather than a no-op or fast-path branch.

---

## 2. Check Baseline Fidelity

1. Compare the benchmark's baseline function against the actual pre-change implementation (`git show <base-ref>:<path>`).
2. Flag strawman baselines that omit existing optimizations or alter control flow relative to base.

---

## 3. Reproduce Head vs. Base in Isolated Worktrees

1. Provision isolated head and base worktrees (via `git-expert/scripts/wt_test.sh` or `github/scripts/review_worktree.sh`) — never benchmark against a dirty working tree.
2. Run multi-iteration benchmarks on both head and base (e.g., `go test -bench=... -benchmem -count=6` or language equivalent).
3. Report the measured comparison table in `@templates/performance-audit-report.md`; challenge headline speedup claims whenever measured deltas fail to reproduce or the code mechanism cannot explain the delta.
