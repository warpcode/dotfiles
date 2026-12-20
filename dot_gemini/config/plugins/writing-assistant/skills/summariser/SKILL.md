---
name: summariser
description: >
  Condense documents, meetings, emails, PRs, specs, outage logs, or long
  context into five strict modes: executive, action, technical, incident, or
  distill. Use when asked to "summarise", "summarize", "TL;DR", "distill
  context", "extract action items", or recap post-mortems.
disable-slash-command: true
---

# Summariser

Produce predictable, verifiable summaries by enforcing five strict output modes. **Never "just summarise"**: every output MUST conform to one of the five modes below.

## The Five Strict Modes

| Mode | Audience / Source | Mandatory Output |
|---|---|---|
| `executive` | Stakeholders / PM | 3–5 bullets, bottom-line impact, decisions needed |
| `action` | Meetings / emails | Owners, deliverables, deadlines, and blockers only |
| `technical` | PRs / specs / RFCs | Architecture changes, breaking changes, dependencies, and edge cases |
| `incident` | Logs / post-mortems | Chronological timeline, root cause, blast radius, and mitigation |
| `distill` | Another LLM context window | Dense, lossless context compression preserving facts, constraints, identifiers, and open items |

## Mode Selection Rule

1. **Explicit mode**: If the user names a mode (`executive`, `action`, `technical`, `incident`, `distill`), follow that mode strictly.
2. **Unambiguous inference**: If no mode is named, infer the mode only when the source type and audience make it unambiguous (see `@references/modes.md`), declare `Mode: <mode>` on the first line, and proceed.
3. **Ambiguous request**: If the user asks to "just summarise" with no clear audience or source cue, ask which of the five modes to use instead of emitting generic prose.

## Core Invariants

- **Prefix with `Mode: <mode>`** so callers and downstream tools can verify the contract used.
- **Preserve source fidelity**: Never invent owners, deadlines, root causes, metrics, or decisions. Mark missing required fields explicitly as `TBD`, `Unknown`, or `[UNSTATED]`.
- **Keep exact identifiers**: Preserve ticket IDs, PR numbers, timestamps (with timezone), file paths, error codes, versions, and quantitative figures verbatim.
- **Plain, direct prose**: Apply `natural-writing` rules — no padded intros (*"Here is a summary of..."*), no closing morals, no promotional adjectives, and no chatbot residue.
- **No silent truncation**: If input length or ambiguity leaves part of the source uncovered, state the gap explicitly.

## Reference Routing

| Need | Reference | Load When |
|---|---|---|
| Full mode specs, output templates & exclusions | `@references/modes.md` | Every summarisation run before formatting output |
| Removing AI phrasing tells from prose | `natural-writing` (sibling skill) | Tightening prose inside `executive` or `technical` summaries |
