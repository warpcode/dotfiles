# Authoring & Superseding ADRs Workflow

Portable single-agent procedure for creating, evaluating, or superseding Markdown Architecture Decision Records (MADRs) in `docs/adr/`.

---

## 1. Check Existing Decisions

1. Inspect `docs/adr/README.md` to confirm whether an active ADR already covers the boundary and determine the next sequential 4-digit number (`NNNN-<kebab-slug>.md`).
2. Never overwrite an accepted ADR's decision body in place; use the supersession protocol in Step 3.

---

## 2. Draft MADR With Ranked Forces & Fitness Function

Using `@templates/adr.md` and `@references/adr-guide.md`:
1. Rank decision drivers explicitly across **P0 (Non-Negotiables)**, **P1 (Differentiators)**, and **P2 (Tie-Breakers)**.
2. Compare **at least two viable options** (including "Do Nothing") with explicit pros, cons, and rejection rationale.
3. Write the canonical MADR statement:
   > *In the context of **[scope]**, facing **[forces]**, we decided to **[option]** to achieve **[benefit]**, accepting **[trade-off]**.*
4. Define a concrete, runnable **Automated Fitness Function** command (linter, static check, or test suite) and exact CI failure condition — never vague manual checks.

---

## 3. Supersession & Acceptance Gate

When replacing an accepted ADR:
1. Author the new `NNNN-<slug>.md` with `Supersedes: [ADR-xxxx](xxxx-slug.md)`.
2. Update the old ADR header to `Status: Superseded by [ADR-NNNN](NNNN-slug.md)`.
3. Update `docs/adr/README.md` and flag dependent `REQ-*` / `TSK-*` items `Needs Review`.

Confirm before marking `Accepted`:
- [ ] `P0`/`P1`/`P2` forces ranked and `>= 2` options evaluated.
- [ ] Canonical MADR statement and trade-offs complete.
- [ ] Automated fitness function specifies a runnable command.
- [ ] `docs/adr/README.md` and bidirectional supersession links updated.
