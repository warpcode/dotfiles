---
name: ai-authoring
description: >
  Unified Knowledge Centre for authoring, auditing, and validating AI artifacts
  across Claude, Copilot, Cursor, Antigravity, Codex, OpenCode, and Hermes:
  skills (SKILL.md, scripts, evals), agents and subagents, slash commands and
  workflows, persistent rules (AGENTS.md, CLAUDE.md, .mdc, .instructions.md),
  lifecycle hooks (PreToolUse, PostToolUse), system prompts, and scheduled
  maintenance agents (Bolt, Sentinel, janitor agents). Use when creating,
  updating, converting, or validating any AI customization artifact.
---

# AI Authoring Knowledge Centre

Unified reference hub and validator suite for authoring AI customization artifacts across platforms.

## Architecture: Knowledge Centre vs. Agent

Skills are **Domain Knowledge Centres + Single-Agent Workflows + Black-Box Scripts**; Agents own **Role Personas, Multi-Skill Orchestration & Isolated Subagent Fan-Out**. See `@references/artifact-decision-matrix.md` for the canonical decision matrix across all artifact types:

| Artifact | Owns | Authoring Guide |
|---|---|---|
| **Skill** (`SKILL.md`, `references/`, `workflows/`, `scripts/`, `evals/`) | Domain knowledge, 1-hop single-agent workflows, schemas, deterministic scripts, mandatory evals | `@references/skills.md` |
| **Agent / Subagent** (`*.agent.md`, `*.md`) | Role personas, step ordering, multi-step orchestration, isolated contexts | `@references/agents.md` |
| **Command** (`/name`, `*.prompt.md`) | Thin user-invoked entrypoints & parameter binding | `@references/commands.md` |
| **Rule** (`AGENTS.md`, `*.instructions.md`, `.mdc`) | Persistent always-on, path-scoped, or model-decision guardrails | `@references/rules.md` |
| **Hook** (`hooks.json`, `.github/hooks/`, plugins) | Deterministic lifecycle gates, blockers, formatters, rule simulation | `@references/hooks.md` |
| **Prompt Pattern** (5-layer stack, topologies) | Prompt body craft, Mermaid.js diagrams, scheduled maintenance prompts | `@references/prompts.md` |

### Hard Prohibitions for `SKILL.md`

- **No subagent JSON orchestration or delegation protocols in `SKILL.md`** — multi-agent orchestration belongs in `.github/agents/*.agent.md` or `.github/prompts/*.prompt.md`.
- **No dated war stories or chronological post-mortems in `SKILL.md`** — distill timeless gotchas into `@references/` and turn repeated commands into `@scripts/`.
- **No shell loops, `jq` chains, or inline `python3 -c` in `SKILL.md`** — put deterministic logic behind `--help` in `@scripts/`.

## Domain Routing Hub

| Need | Reference / Workflow | Key Templates |
|---|---|---|
| Choosing Skill vs. Agent vs. Command vs. Rule vs. Hook | `@references/artifact-decision-matrix.md` | `templates/knowledge-centre.md` |
| Creating or auditing a Skill package | `@references/skills.md` | `templates/knowledge-centre.md`, `templates/skills/` |
| Running skill schema, trigger, and task evals | `@workflows/run-skill-evals.md` | `evals/evals.json` |
| Creating or auditing an Agent / Subagent | `@references/agents.md` | `templates/agents/` |
| Creating or auditing a Slash Command / Workflow | `@references/commands.md` | `templates/commands/` |
| Creating or transpiling Rules / `AGENTS.md` | `@references/rules.md` | `templates/rules/` |
| Creating or debugging Lifecycle Hooks | `@references/hooks.md` | `templates/hooks/` |
| Designing system prompts, topologies, or Mermaid diagrams | `@references/prompts.md` | `templates/prompts/` |
| Scheduled repo-maintenance prompts (`Bolt`, `Sentinel`, etc.) | `@references/prompts/maintenance-agents.md` | `references/prompts/maintenance-agents/protocol.md` |

## Black-Box Validators & Scripts

Run scripts relative to `<skill-dir>/scripts/` (pass `--self-test` or `--help` without reading source code):

| Script | Invocation | Purpose | Run When | Output Schema |
|---|---|---|---|---|
| `@scripts/validate.py` | `python3 <skill-dir>/scripts/validate.py [--strict-evals] [--json] <skill-dir>` | Validate skill package structure, `@workflows/`/`@references/` links, script compile/tests, and `evals/evals.json` | Creating, editing, or auditing any skill package | Text `<check> : PASS\|FAIL\|WARN` or JSON `{results, failed}` (exit `0`/`1`) |
| `@scripts/run_evals.py` | `python3 <skill-dir>/scripts/run_evals.py --mode schema\|triggers\|tasks [--json] [--out <path>] <skill-dir>` | Enforce eval schema + 100% workflow coverage, simulate metadata-only routing, and aggregate task benchmarks | Verifying skill routing accuracy or task pass rates | Text `PASS\|FAIL` summary by default; with `--json`/`--out`: `{mode, ok, results}` (or `{skill_name, iteration, ok, configurations, delta_pass_rate, gaps}` with `--mode tasks --grade-dir`) (exit `0`/`1`) |
| `@scripts/audit_bundled_scripts.py` | `python3 <skill-dir>/scripts/audit_bundled_scripts.py [--sessions 200] [--json] <skill-dir>` | Audit empirical bundled script usage across recent sessions | Reviewing script consolidation or obsolescence | JSON `{skills, total_skills, total_scripts}` (exit `0`/`1`) |
| `@scripts/validate_agents.py` | `python3 <skill-dir>/scripts/validate_agents.py <agent-path>` | Validate cross-platform subagent definitions | Creating or editing `.agent.md` / agent specs | Per-check `PASS\|FAIL\|WARN` lines (exit `0`/`1`) |
| `@scripts/validate_antigravity.py` | `python3 <skill-dir>/scripts/validate_antigravity.py <agent-path>` | Strict validator for Antigravity subagent frontmatter & tools | Editing Antigravity-compatible agents | Per-check `PASS\|FAIL\|WARN` lines (exit `0`/`1`) |
| `@scripts/validate_commands.py` | `python3 <skill-dir>/scripts/validate_commands.py <command-path>` | Validate slash commands, frontmatter, placeholders, and shell pre-exec safety | Creating or editing `.prompt.md` / slash commands | Per-check `PASS\|FAIL\|WARN` lines (exit `0`/`1`) |
| `@scripts/validate_rules.py` | `python3 <skill-dir>/scripts/validate_rules.py <rule-path>` | Validate rules/instructions syntax, dialects, globs, and token budgets | Creating or editing `AGENTS.md` / `.instructions.md` / `.mdc` | Per-check `PASS\|FAIL\|WARN` lines (exit `0`/`1`) |
| `@scripts/validate_hooks.py` | `python3 <skill-dir>/scripts/validate_hooks.py <hook-path>` | Validate lifecycle hook configs, matchers, events, and handler executables | Creating or editing `hooks.json` or hook scripts | Per-check `PASS\|FAIL\|WARN` lines (exit `0`/`1`) |
