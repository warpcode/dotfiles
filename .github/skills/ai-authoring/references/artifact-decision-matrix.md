# Artifact Decision Matrix (Knowledge Centre vs. Agent)

Single canonical reference inside `ai-authoring` for choosing the right AI customization artifact.

## Architecture Boundary

- **Skills = Domain Knowledge Centres + Single-Agent Workflows + Black-Box Scripts**: *What* to know, portable 1-hop checklists (`workflows/`), and deterministic scripts (`scripts/`), loaded on demand and verified by `evals/evals.json`.
- **Agents = Role Personas & Multi-Agent Orchestration**: *Who* executes, *in what order*, and parallel subagent fan-out in an isolated context window.
- **Commands = Thin Entrypoints**: Parameterized `/name` shortcuts that invoke an agent or load a skill.
- **Rules & Hooks = Always-On Guardrails**: Rules (`AGENTS.md`, `*.instructions.md`) guide probabilistically via prompt context; Hooks (`hooks.json`, plugins) enforce deterministically via lifecycle code.
- **Prompt Patterns = Cognitive Craft**: System prompt structure, 5-layer stack, orchestration topologies, scheduled maintenance prompts, and Mermaid.js diagrams.

## Choosing the Right Artifact

| Requirement | Artifact | Typical Location / Mechanism | `ai-authoring` Guide |
|---|---|---|---|
| Domain knowledge hub, API/tool references, timeless pitfalls, portable single-agent workflows, deterministic black-box scripts, and evals | **Skill** | `.github/skills/<name>/SKILL.md`, `references/`, `workflows/`, `scripts/`, `evals/` | `references/skills.md` |
| Role personas, multi-agent / subagent orchestration, isolated context window & least-privilege tools | **Agent / Subagent** | `.github/agents/*.agent.md`, `.agents/agents/*.md`, `.claude/agents/*.md` | `references/agents.md` |
| Thin user-invoked parameterized shortcut (`/name`) | **Command** | `.github/prompts/*.prompt.md`, `.claude/commands/*.md`, `.agents/workflows/*.md` | `references/commands.md` |
| Always-on or path-scoped conventions & safety invariants | **Rule** | `AGENTS.md`, `*.instructions.md`, `.mdc`, `.claude/rules/` | `references/rules.md` |
| Deterministic lifecycle gate, command blocker, auto-formatter, or dynamic rule simulator | **Hook** | `hooks.json`, `.github/hooks/*.json`, `.opencode/plugins/*.ts` | `references/hooks.md` |
| Prompt body craft, 5-layer cognitive stack, scheduled maintenance prompts, Mermaid.js flows | **Prompt Pattern** | Inline body / `references/prompts/maintenance-agents.md` | `references/prompts.md` |

## Placement & Boundary Rules

1. **Skills own knowledge, portable single-agent workflows, and scripts; Agents own personas and multi-agent orchestration.** Keep `workflows/*.md` free of personas, subagent JSON delegation, and harness-specific tool names, and link them 1-hop from `SKILL.md`. Do not embed multi-agent orchestration in `SKILL.md` when an Agent or Command belongs there.
2. **Keep Commands thin.** A command should bind parameters and route to an Agent or Skill rather than duplicating domain knowledge or long SOPs.
3. **Rules guide; Hooks enforce.** Use Rules for coding conventions and judgment defaults; pair them with Hooks whenever a hard binary gate (security, formatting, verification) is mandatory.
4. **Never accumulate war stories in `SKILL.md`.** Distill timeless API or tool gotchas into `references/*.md` and turn repeated multi-call shell sequences into `scripts/*`.
