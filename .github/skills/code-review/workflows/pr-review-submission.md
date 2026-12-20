# GitHub PR Thread Reconciliation & Review Submission Workflow

Portable procedure for Phase 5 (reconciling prior review threads) and Phase 7 (anchor-gating and submitting formal GitHub PR reviews) using the `github` Knowledge Centre scripts.

---

## Prerequisites

- Confirmed explicit `<owner>/<repo>` and PR number `<n>` (never infer from a bare number).
- Completed Phase 1–4 evidence and Phase 6 validated report (`@scripts/check_coverage_ledger.py --strict` exit `0`).
- Read `@references/severity-and-disposition.md` for event and tone rules.

---

## Step 1: Fetch & Reconcile Prior Review Threads (Phase 5)

1. List all open and outdated review threads via `github/scripts/list_pull_request_review_threads.sh --repo <owner/repo> --pull-number <n>`.
2. Confirm returned thread count matches GraphQL `totalCount`. If paginated or incomplete, record an explicit `GAP` before drafting new comments.
3. Classify every unresolved thread by inspecting the **current head blob** (not stale review diff snippets):
   - **`FIXED_IN_HEAD`**: Verified resolved in current head content → queue GraphQL node ID in `resolve_ids[]` (resolve silently without noise replies).
   - **`STILL_OPEN`**: Defect remains in head → keep unresolved; avoid filing a duplicate new finding; queue follow-up reply in `reply_items[]` if needed.
   - **`PARTIALLY_ADDRESSED`**: Partial fix or regression introduced → queue reply in `reply_items[]` with exact head `path:line` evidence and ensure finding stays tracked under `REQUEST_CHANGES`.
   - **`SUPERSEDED`**: File/code removed or obsolete → verify no dangling reference remains, then queue in `resolve_ids[]` with rationale.
4. Deduplicate new Phase 2–4 findings against `STILL_OPEN` and `PARTIALLY_ADDRESSED` threads so the author receives each defect once.

---

## Step 2: Check Authorship & Special PR Rules

1. **Bot-authored PRs** (e.g., automated dependency or coding bots): Every actionable finding — including merge-conflict blockers — MUST be submitted as an inline file/line comment (`side: "RIGHT"`) alongside a brief neutral review body. Bots ignore body-only findings.
2. **Self-authored PRs**: GitHub rejects `REQUEST_CHANGES` and `APPROVE` with HTTP 422 on PRs authored by the submitting account. Use event `COMMENT` and state the effective disposition plainly inside the report summary.

---

## Step 3: Verify Head SHA & Anchor Integrity (Phase 7 Preflight)

1. Re-verify the PR head has not moved since Phase 1:
   ```bash
   bash <github-skill-dir>/scripts/pr_preflight.sh --repo <owner/repo> --pr <n> --expect-sha <sha>
   ```
   If the SHA moved, halt submission and re-run Phases 1–6 against the new head.
2. Build the review payload JSON with every inline comment anchored strictly to post-change `+` lines (`side: "RIGHT"`) using `github/scripts/build_review_payload.py` (or pass `--spec <spec.json>` directly to `submit_review.sh`).
   - For `APPROVE`: body MUST be empty (`--body ""`) and inline comments array MUST be empty (`[]`).
   - For mixed line-anchored + file-level comments: follow `github/references/reviews.md` (GraphQL `addPullRequestReview` → `addPullRequestReviewThread` → `submitPullRequestReview`).
3. Validate anchors and dry-run submission (no mutation):
   ```bash
   bash <github-skill-dir>/scripts/verify_review_anchors.sh --diff <pr.diff> --payload <payload.json> --head <head-ref>
   bash <github-skill-dir>/scripts/submit_review.sh --spec <spec.json> --repo <owner/repo> --pr <n> --validate-only
   ```
   Save ephemeral diffs and payloads in `/tmp/` or conversation scratch — never inside the repository working tree.

---

## Step 4: Explicit Approval Gate

Before executing any mutating GitHub command, present the user with:
- Target `<owner>/<repo>#<n>` and verified head SHA.
- Exact review event (`APPROVE` with empty body, `REQUEST_CHANGES`, or `COMMENT`).
- Full list of inline comments (`path:line`, severity, exact text) and review body (if any).
- Exact thread IDs queued for resolution (`resolve_ids[]`) and replies (`reply_items[]` with integer REST `databaseId`).

Wait for explicit user confirmation covering that enumerated list.

---

## Step 5: Execute Approved Submission & Thread Actions

1. Submit the validated review payload atomically via `github/scripts/submit_review.sh --spec <spec.json> --repo <owner/repo> --pr <n>` (or `submit_pull_request_review_payload.sh` for pre-verified REST payloads).
2. Resolve verified `FIXED_IN_HEAD` / `SUPERSEDED` threads via `github/scripts/update_pull_request_review_thread_resolution.sh --thread-id <id>` (supports `--thread-ids` batching; outputs plain text — do not parse as JSON).
3. Post approved replies via `github/scripts/reply_to_review_thread.sh --repo <owner/repo> --pr <n> --comment-id <databaseId> --body "..."` using the integer REST `databaseId` (never GraphQL node IDs).
4. Record the submitted review URL, resolved thread count, and replied thread count in the final response.

---

## Anti-Rationalization

- *"I checked the thread's quoted diff snippet, so it's still broken."* → Outdated snippets hide fixes pushed in later commits. Always verify against the current head blob.
- *"I'll pass the GraphQL thread ID to `reply_to_review_thread.sh`."* → REST replies require the integer `databaseId`. Look it up from `list_pull_request_review_threads.sh`.
- *"I'll add a polite 'LGTM, nice fix!' body on my approval."* → Approvals MUST have an empty body (`--body ""`) and zero inline comments.
