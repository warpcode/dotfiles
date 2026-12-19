---
name: prompt-engineering
description: Structured workflow for designing, auditing, and tightening prompts, system instructions, and reusable prompt templates. Use whenever drafting, reviewing, or refactoring any prompt.
---

# Prompt Engineering Workflow

Follow this checklist when creating, reviewing, or refining prompts and system instructions.

## 1. Define Goal, Role, and Audience
- **Primary objective**: State the exact task the model must accomplish in one clear sentence.
- **Persona / authority**: Specify only the expertise and boundaries needed; avoid theatrical fluff.
- **Context & inputs**: Identify what inputs the prompt receives (user query, code diff, documents, variables) and wrap untrusted or variable inputs in clear delimiters (e.g., XML tags or fenced blocks).

## 2. Specify Constraints and Decision Rules
- **Hard guardrails**: Separate non-negotiable rules ("never fabricate paths", "ask before destructive actions") from soft preferences.
- **Scope boundaries**: Explicitly state what the model must *not* do or infer when information is missing.
- **Uncertainty handling**: Define the fallback behavior when inputs are ambiguous, incomplete, or conflicting (ask clarifying questions, report missing facts, or emit a structured error).

## 3. Lock the Output Contract
- **Format**: Define exact structure (Markdown sections, JSON schema, diff, table, or plain prose) and length/conciseness expectations.
- **Examples (few-shot)**: Add 1–2 concise input/output examples only when formatting or edge-case classification is subtle.
- **Variables / placeholders**: Use consistent, descriptive placeholder syntax (e.g., `{{input}}` or `<context>`) and document every required input.

## 4. Audit for Failure Modes & Edge Cases
Check the draft against common prompt bugs:
- **Contradictions**: Do two rules conflict under edge cases (e.g., "always be brief" vs. "explain every step in full")? Define priority order.
- **Ambiguous pronouns / triggers**: Replace vague "it", "properly", or "as needed" with observable conditions.
- **Injection & boundary leaks**: Ensure user/data sections cannot override system instructions.
- **Context bloat**: Cut redundant restatements; keep every sentence earning its tokens.

## 5. Deliver & Tighten
- When reviewing an existing prompt, present:
  1. **Key gaps / failure risks** (concise, prioritized).
  2. **Revised prompt** ready to drop in.
  3. **Rationale** for non-obvious changes and any remaining assumptions to confirm.
