# Summariser Mode Specifications

Exact schemas, inclusion/exclusion rules, and selection guidance for the five strict summarisation modes. Every summary MUST begin with `Mode: <mode>`.

---

## Mode Selection Matrix

| Source Artifact | Likely Audience / Intent | Default Mode |
|---|---|---|
| Board update, strategy doc, quarterly report, long email thread | Stakeholder / PM briefing | `executive` |
| Meeting transcript, standup notes, email thread with tasks | Tracking follow-ups | `action` |
| Pull request diff, RFC, design doc, technical specification | Engineering review | `technical` |
| Alert log, outage transcript, Slack war-room export, post-mortem draft | Incident review / handoff | `incident` |
| Long conversation, multi-doc research bundle, prompt payload | Feeding another LLM context window | `distill` |

If two modes fit equally well (for example, an incident post-mortem requested by a VP who might want `executive` or `incident`), ask the user to choose rather than blending modes or falling back to generic prose.

---

## 1. `executive`

**Audience**: Stakeholders, executives, product managers.

**Output Template**:

```markdown
Mode: executive

- [Key point 1 — concrete fact or outcome]
- [Key point 2 — concrete fact or outcome]
- [Key point 3 — concrete fact or outcome]
(3–5 bullets total; no more, no fewer)

**Bottom-line impact**: [Cost, schedule, revenue, risk, or customer effect. Write `[UNSTATED]` if the source gives no impact.]
**Decisions needed**: [Specific decision(s), decision owner, and deadline — or `None stated`.]
```

**Hard rules**:
- Strictly 3–5 bullets in the lead section. Combine minor points rather than exceeding 5 bullets; do not pad below 3 if the source genuinely has fewer facts (note why instead).
- Lead with outcomes and risk, not process chronology.
- Exclude implementation internals, code snippets, and meeting banter unless they directly change risk, cost, or schedule.

---

## 2. `action`

**Audience**: Meeting participants, project coordinators, email recipients.

**Output Template**:

```markdown
Mode: action

| Owner | Deliverable | Deadline | Blocker / Dependency |
|---|---|---|---|
| [Name or `TBD`] | [Concrete action/output] | [Date/time or `TBD`] | [Blocker or `None`] |
```

**Hard rules**:
- Owners, deliverables, deadlines, and blockers **only**.
- Do NOT include background discussion, opinions, decisions without tasks, or meeting recap prose.
- If an action has no assigned owner or deadline in the source, write `TBD` — never guess or assign silently.
- If no blockers are stated, write `None` (or `[UNSTATED]` when the source implies unresolved issues without naming them).
- If the source contains zero action items, emit `No action items stated in source.` instead of inventing tasks.

---

## 3. `technical`

**Audience**: Engineers reviewing pull requests, RFCs, or technical specifications.

**Output Template**:

```markdown
Mode: technical

**Architecture changes**:
- [Component/layer/data-flow changes, file/module/API identifiers]

**Breaking changes**:
- [API, schema, CLI flag, config, or behavioural breaks — or `None stated`]

**Dependencies**:
- [New/removed/upgraded libraries, services, migrations, env vars, feature flags — or `None stated`]

**Edge cases & risks**:
- [Boundary conditions, concurrency/retry behaviour, failure modes, rollback limits, untested paths — or `None stated`]
```

**Hard rules**:
- Preserve exact symbol names, endpoints, config keys, schema fields, and version numbers.
- Exclude marketing copy, project management status updates, and high-level goal restatements already captured by titles.
- Distinguish explicitly documented breaking changes/edge cases from inferred risks (label inferences clearly as `[Inferred risk]`).

---

## 4. `incident`

**Audience**: On-call engineers, SREs, incident commanders, post-mortem readers.

**Output Template**:

```markdown
Mode: incident

**Timeline**:
- `[YYYY-MM-DD HH:MM TZ]` — [Event / alert / action / state change]

**Root cause**: [Confirmed trigger and contributing cause — or `Unknown (not established in source)`]

**Blast radius**: [Affected services, regions, users/customers, duration, error rate/data loss — mark missing dimensions `[UNSTATED]`]

**Mitigation**:
- **Immediate**: [What stopped or contained the impact, or `None stated`]
- **Follow-up**: [Preventive/remediation actions with owner/ticket if stated, or `None stated`]
```

**Hard rules**:
- Sort the timeline strictly chronologically and retain original timestamps/timezones verbatim (mark missing timestamps `[time unstated]`).
- Never speculate on root cause; if logs show only symptoms, state the symptom and write `Unknown` for confirmed root cause.
- Separate immediate containment from permanent remediation.
- Exclude unrelated chatter and blame language.

---

## 5. `distill`

**Audience**: Another LLM's context window (or agent handoff).

**Output Template**:

```markdown
Mode: distill

**Goal / Context**: [1–2 tight lines stating scope and objective]
**Facts & Decisions**: [Compact bullet or semicolon-delimited lines retaining every material fact, decision, rationale, constraint, threshold, and metric]
**Identifiers & Paths**: [Exact names, URLs, paths, IDs, versions, commands, error strings, dates]
**Open Questions / Unresolved**: [Unanswered items, conflicts, assumptions, `[UNSTATED]` gaps]
```

**Hard rules**:
- Optimise for **maximum fact density per token** while staying **lossless** for decisions, constraints, exact numbers, IDs, negation (`MUST NOT` vs `SHOULD NOT`), and unresolved conflicts.
- Strip filler, greetings, narrative transitions, repetition, and rhetorical framing completely.
- Do NOT drop caveats, conditional logic (*"only if X"*), or minority objections that change downstream reasoning.
- Do NOT replace specific values with vague paraphrases (*"a few hours"* instead of *"3.5h"*).
- Do NOT write conversational prose or instructions not present in the source.

---

## Source Fidelity & Gap-Marking Rules

- Use consistent gap markers: `TBD` (missing owner/deadline in `action`), `Unknown` (unestablished root cause in `incident`), and `[UNSTATED]` (omitted impact/scope/detail across modes).
- If the source contains conflicting statements, report both with attribution rather than silently picking one.
- Match the source's locale spelling unless the user specifies otherwise (default British English).
