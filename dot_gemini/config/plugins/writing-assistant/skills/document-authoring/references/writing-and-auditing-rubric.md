# Document Writing & Auditing Rubric

End-to-end checklist for drafting new documents and structured rubric for auditing existing drafts without rewriting unprompted.

---

## Pre-Release Drafting Checklist

- [ ] **Audience & authority verified**: Right recipient, CC/visibility, tone, and locale spelling/date format.
- [ ] **Purpose clear in opening**: Reader knows why the document exists and what is needed within 10 seconds.
- [ ] **Single concrete CTA or declaration**: Exact action, owner, deadline, or formal declaration present.
- [ ] **Facts verified**: Names, dates, times, references, figures, and enclosures cross-checked; gaps marked `[VERIFY: ...]` or `[UNSTATED]`.
- [ ] **No unintended commitments or risk**: Free of speculative admissions, unsubstantiated accusations, venting, or missing confidentiality markers.
- [ ] **AI tells stripped**: Run `natural-writing` (and `../natural-writing/scripts/scan_tells.py` for long-form drafts).

---

## Six-Dimension Auditing Rubric

Score each applicable dimension (`Pass` / `Needs Revision` / `Critical Gap`) and cite exact quotes or paragraph/line locations:

| # | Dimension | What to Check | Common Defects |
|---|---|---|---|
| 1 | **Purpose & CTA** | Is the core point, ask, or remedy stated clearly up front and closed cleanly? | Buried ask; missing deadline; vague *"let me know your thoughts"* |
| 2 | **Audience & Register Fit** | Does formality, warmth, firmness, and locale match stakes and relationship? | Jumping Tone Ladder levels; mixing UK/US salutations or dates; jargon mismatch |
| 3 | **Structure & Scannability** | Does layout match the document type (`BLUF`, four-zone email, numbered statement paras)? | Walls of text; missing headers/ref lines; chronological sprawl in decision memos |
| 4 | **Evidence & Completeness** | Are claims backed by dates, metrics, quotes, or exhibits; are gaps disclosed? | Missing enclosures; hearsay stated as direct fact; unattributed *"experts say"* |
| 5 | **Tone, Legal & Reputational Risk** | Is phrasing factual, non-defamatory, accountable, and safe if forwarded/quoted? | Blame/accusations; premature legal admissions; passive-aggressive phrasing; leaking sensitive info |
| 6 | **Clarity & Anti-AI-Tell Hygiene** | Active voice, plain verbs, tight sentences, zero filler or AI writing tells? | Hollow openers; inflated significance; reflexive triplets; chatbot residue; synonym cycling |

---

## Standard Audit Report Format

When asked to **audit** or **review only** a document, produce this structure (do NOT supply a full rewrite unless requested):

```markdown
### Audit Summary
- **Document type & assumed audience**: [Type / audience / locale]
- **Overall readiness**: `Ready` | `Minor edits needed` | `Do not send yet`
- **Scanner density** *(if `scan_tells.py` was run)*: [hits per 100 words, or `Not run`]

### Findings

| Severity | Dimension | Quote / Location | Issue | Suggested Rewrite / Fix |
|---|---|---|---|---|
| `High` | [e.g. Tone / Risk] | [Exact short quote or para #] | [Why it fails or creates risk] | [Concrete fix] |

### Unverified Facts & Missing Inputs
- [Any `[VERIFY: ...]`, missing dates, references, owners, or legal/HR review flags]
```

**Severity calibration**:
- `High`: Legal/HR/reputational risk, factual error, wrong recipient/tone escalation, buried/missing primary ask, broken UK/US formal pairing on official correspondence, or fabricated/hearsay-as-fact claim.
- `Medium`: Structural drift, missing context/evidence reference, inconsistent numbers, weak scannability, or clusters of AI writing tells (>3 hits per 100 words).
- `Low`: Minor tightening, word choice, or formatting polish.

---

## Audit Boundaries

- Treat `scan_tells.py` hits as heuristics, never as proof of authorship.
- Never silently "launder" weak or unverified claims during revision: flag them under **Unverified Facts & Missing Inputs**.
- Respect author voice — flag genuine defects and tells rather than imposing generic house prose when the original wording works.
