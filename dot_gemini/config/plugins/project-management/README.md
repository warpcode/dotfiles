# project-management

Antigravity plugin providing an isolated `project-management` agent and bundled
tracker-agnostic project-management knowledge.

## Contents

- `plugin.json` — Plugin manifest and starter prompts.
- `agents/project-management.md` — Isolated project-management specialist.
- `skills/project-management/SKILL.md` — Ticket writing, auditing, workflow,
  dependency-DAG, reporting, and evidence verification guidance.
- `skills/project-management/scripts/validate_dag.py` — Dependency-DAG,
  sizing, ready-frontier, and critical-path validator.

## Sync

```bash
chezmoi apply ~/.gemini/config/plugins/project-management
```
