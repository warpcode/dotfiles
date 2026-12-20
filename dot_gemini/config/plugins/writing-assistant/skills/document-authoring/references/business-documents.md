# Business Documents & Memos

Structures and drafting rules for decision memos, executive briefs, proposals, business cases, status/board reports, and formal internal notices.

---

## 1. Decision Memo / Executive Brief

Use the **Pyramid Principle / BLUF** (Bottom Line Up Front): state the decision or recommendation before supporting analysis so senior readers can act in 30 seconds.

**Structure (1–2 pages target)**:
1. **Header**: `To:`, `From:`, `Date:`, `Subject:`, `Decision deadline:`, `Status:` (`Draft` / `For Decision` / `For Information`).
2. **Recommendation / Decision Required** (2–4 lines): Exact ask, owner, and deadline.
3. **Context & Problem**: Minimum background needed to evaluate the trade-off, with verified metrics.
4. **Options Evaluated** (table or compact bullets): Always include the realistic **Do nothing / Status quo** baseline alongside 2–3 viable options (`Option`, `Cost / Effort`, `Upside`, `Risk / Trade-off`).
5. **Rationale**: Why the recommended option beats the alternatives on the stated criteria.
6. **Next Steps & Owners**: Concrete post-decision actions with dates (or `TBD`).

**Anti-patterns**:
- Burying the ask in section 5.
- Listing only one option framed as inevitable when real trade-offs exist.
- Using unquantified claims (*"significantly improves performance"*) where numbers or `[UNSTATED]` belong.

---

## 2. Proposal / Business Case

**Structure**:
1. **Executive Summary**: Problem, proposed solution, headline cost/benefit, and requested approval.
2. **Problem Statement & Cost of Inaction**: Specific pain point, affected users, and baseline metric.
3. **Proposed Solution & Scope**: Deliverables, **Explicit Non-Goals** (what is out of scope), and key assumptions.
4. **Implementation Plan & Timeline**: Phases, milestones, dependencies, and exit criteria.
5. **Costs & Resourcing**: One-off and recurring costs, headcount, tooling, and budget source (mark unknowns `[VERIFY: ...]`).
6. **Risks & Mitigations**: Likelihood/impact and concrete mitigation owner for the top 3–5 risks.
7. **Success Metrics**: Measurable targets, measurement method, and review date.
8. **Approval Ask**: Exact sign-off needed (budget, scope, start date).

---

## 3. Status / Board Report

Keep comparable across reporting cycles by locking section order and metric definitions:

1. **Overall Status** (`Green` / `Amber` / `Red` with one-line reason if not Green).
2. **Key Outcomes Since Last Update**: Completed deliverables and verified metrics (not activity lists).
3. **Risks, Blockers & Escalations**: Issue, owner, impact, and specific help/decision needed.
4. **Next Period Priorities**: Top 3–5 commitments with target dates.
5. **Metrics Snapshot**: Compact table showing `Metric`, `Current`, `Previous`, `Target`, `Trend`.

---

## 4. Formal Internal Notice / Announcement

Use for policy updates, organisational changes, outages, or mandatory deadlines.

**Structure**:
1. **What is changing** (sentence one, plain facts).
2. **Who is affected** (teams, regions, roles, or systems — explicitly state who is *not* affected if ambiguity exists).
3. **Effective date & deadline** (exact date, time, timezone).
4. **What you need to do** (numbered steps, or *"No action required"*).
5. **Why & FAQ / Contact** (brief factual rationale + single point of contact or link for questions).

---

## Formatting & Quality Checks

- Use **tables** for options, metrics, risks, and action lists; keep narrative prose in short paragraphs (2–4 sentences).
- Give headings descriptive takeaways where helpful (*"Option B saves £40k/yr with 6-week migration"* vs *"Analysis"*).
- Do not repeat exact numbers inconsistently across executive summary and body tables.
- Before circulating, run an audit pass using `@references/writing-and-auditing-rubric.md` and strip AI tells via `natural-writing`.
