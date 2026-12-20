# project-management

Antigravity plugin providing an isolated `project-management` agent and the bundled `pm-delivery` skill for tracker-agnostic ticket authoring, backlog auditing, vertical decomposition, DAG validation, workflow selection, and evidence-based progress reconciliation.

## Contents

- `plugin.json` — Plugin manifest and starter prompts.
- `agents/project-management.md` — Custom agent configured with:
  - `mainAgent: true` and `subagent: true`
  - `model: pro`
  - `commandExecutionPolicy: sandbox`
  - `excludeDefaultComponents: true`
  - `inheritMcp: false` and `inheritCustomizations: false` (no inherited MCP servers or external customizations)
  - Explicit `tools` allowlist and relative `skills` reference to `../skills/pm-delivery`
- `skills/pm-delivery/SKILL.md` — 1-hop routing hub (`disable-slash-command: true`) with:
  - `workflows/` — `write-ticket.md`, `audit-tickets.md`, `decompose-and-validate.md`, `choose-workflow.md`, `reconcile-progress.md`
  - `references/` — `ticket-writing.md`, `ticket-auditing.md`, `workflow-methodologies.md`, `tracking-and-reporting.md`
  - `templates/` — `ticket.md`, `ticket-audit.md`, `progress-report.md`
  - `scripts/validate_dag.py` (+ `scripts/tests/test_validate_dag.py`) — Dependency-DAG, cycle, sequencing-breach, sizing, ready-frontier, status-rollup, and critical-path validator
  - `evals/` — `evals.json` and deterministic `fixtures/`

## Adding More Plugin Skills

1. Create `skills/<skill-name>/SKILL.md` inside this plugin directory with standard `name`, `description`, and `disable-slash-command: true` YAML frontmatter.
2. Add `../skills/<skill-name>` to the `skills:` list in `agents/project-management.md`.
3. Sync changes to `~/.gemini/config/plugins/project-management` with:
   ```bash
   chezmoi apply ~/.gemini/config/plugins/project-management
   ```
