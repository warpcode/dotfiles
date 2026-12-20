---
name: document-authoring
description: >
  Draft, reply to, revise, or audit workplace and official documents. Use when
  writing or reviewing routine/difficult emails, formal letters,
  witness/HR/public/press statements, complaints, resignations, decision
  memos, briefs, proposals, business cases, reports, or notices.
disable-slash-command: true
---

# Document Authoring Knowledge Centre

Standards for drafting, revising, and auditing clear, accurate, appropriately calibrated emails and formal documents.

## Core Composition Standards

- **Context minimums**: Establish **Who** (recipient, authority, relationship), **Why** (purpose and desired outcome), **Action** (concrete ask, decision, or record purpose), and **Tone** (register, firmness, legal/HR sensitivity) before drafting. Note any inferred assumptions explicitly; ask concisely only when missing high-stakes context would materially alter liability, tone, or accuracy.
- **Preserve the sender's voice**: Write natural, direct prose suited to the medium rather than stiff boilerplate.
- **Structure for the document type**: Lead with the purpose or bottom line (`BLUF`) for memos, emails, and business letters; use chronological numbered paragraphs for formal statements; close with one clear next step, deadline, or declaration.
- **Precision over filler**: Prefer active voice, named parties, exact dates/times (with timezone where relevant), and verifiable figures. Cut hollow openers (*"I hope this email finds you well"*, *"Please do not hesitate to"*) and passive-aggressive phrasing (*"As per my last email"*).
- **Locale & convention**: Match the requested or house-style locale; default to British English (and UK salutation/sign-off pairings on formal letters) when unspecified.
- **Honesty & risk**: Never fabricate facts, dates, witnesses, citations, or commitments. Insert `[VERIFY: ...]` placeholders for unconfirmed specifics and flag defamatory, legally sensitive, or unverified claims before finalising.

## Reference Routing

| Need | Reference | Load When |
|---|---|---|
| Routine emails, tone matrix & templates | `@references/tone-and-templates.md` | Drafting routine asks, thread replies, cold outreach, follow-ups, or apologies |
| Difficult & sensitive emails | `@references/difficult-emails.md` | Conflict, pushback, complaints, bad news, HR issues, escalations, or 5-level Tone Ladder |
| Formal letters (UK & US) | `@references/formal-letters.md` | Official requests, formal complaints/disputes, cover letters, resignation/notice, or reference letters |
| Formal statements | `@references/formal-statements.md` | Witness/incident statements, HR/grievance statements, public/press statements, executive apologies, or policy positions |
| Business documents & memos | `@references/business-documents.md` | Decision memos, executive briefs, proposals, business cases, status/board reports, or formal notices |
| Drafting checklist & audit rubric | `@references/writing-and-auditing-rubric.md` | Auditing, reviewing, scoring, or stress-testing any draft before release |
| Stripping AI phrasing tells | `natural-writing` (sibling skill) | Final pass on long-form, executive, or public prose |
| Structured document compression | `summariser` (sibling skill) | Condensing long source material into `executive`, `action`, `technical`, `incident`, or `distill` mode |

## Review & Anti-Pattern Guardrails

- On email thread replies, read the full history, mirror its register unless shifting deliberately, and avoid re-summarising earlier turns.
- When asked to **audit or review only**, output the structured rubric table without rewriting the entire document unless asked.
- Flag inferred assumptions (formality, jurisdiction, deadlines, recipients, locale) separately below the draft.
- Never draft venting, sarcastic, threatening, or speculative accusations as ready-to-send correspondence.
